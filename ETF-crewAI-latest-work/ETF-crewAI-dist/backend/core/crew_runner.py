"""
CrewAI 执行器 - SSE 流式输出
使用 queue.Queue + asyncio.to_thread 解决事件循环阻塞

关键设计：
1. 使用线程安全的 queue.Queue 作为队列
2. 后台线程直接调用 queue.put() 写入数据
3. async generator 使用 asyncio.to_thread() 异步读取
4. 后台线程包裹完整的 try-except，确保异常不静默丢失
5. 支持 Step Callback 机制，实现思维链透明化
6. ETF真实名称强注入机制，防止LLM幻觉
7. 超时监控与预警机制，支持分段处理和检查点
"""

import asyncio
import logging
import queue
import re
import threading
import time
import traceback
from datetime import datetime
from typing import Any, AsyncGenerator, Dict, Callable, Optional

import compat  # noqa: F401 — apply CrewAI patches before importing crew modules
from crews.etf_crew import create_etf_crew
from compat.pydantic_compat import (
    safe_get_attr,
    is_agent_finish,
    extract_action_fields,
)

logger = logging.getLogger(__name__)

# ETF代码到真实名称的映射字典
# 用于防止LLM幻觉，强制使用正确的ETF名称
ETF_NAME_MAPPING = {
    "512890": "中证红利低波动ETF",
    "515180": "中证红利ETF",
    "159758": "中证红利质量ETF",
    "159941": "广发纳斯达克100ETF",
    "513180": "华夏恒生科技ETF",
    "563360": "中证A500ETF",
    "512660": "国泰中证军工ETF",
    "159995": "华夏国证半导体芯片ETF",
    "512480": "国联安中证全指半导体ETF",
    "512880": "国泰中证军工ETF",
    "510300": "华泰柏瑞沪深300ETF",
    "510500": "南方中证500ETF",
    "159919": "嘉实沪深300ETF",
    "510050": "华夏上证50ETF",
    "159915": "易方达创业板ETF",
    "588000": "华夏上证科创板50ETF",
    "513050": "易方达中证海外互联ETF",
    "513500": "博时标普500ETF",
    "159949": "华安创业板50ETF",
}


def get_etf_real_name(etf_code: str) -> str:
    """
    获取ETF的真实中文名称
    
    参数:
        etf_code: ETF代码
        
    返回:
        ETF真实中文名称，如果未找到映射则返回代码本身
    """
    etf_code = etf_code.strip()
    return ETF_NAME_MAPPING.get(etf_code, etf_code)


class StepCallbackHandler:
    """Step Callback 处理器 - 实现思维链透明化"""

    # 阶段流转定义
    _PHASE_FLOW = [
        ("market_data", "正在拉取市场数据..."),
        ("quantitative", "正在进行量化技术分析..."),
        ("fundamental", "正在进行基本面分析..."),
        ("strategy", "策略师正在撰写分析报告..."),
    ]

    def __init__(self, output_queue: queue.Queue, task_id: str):
        self.output_queue = output_queue
        self.task_id = task_id
        self.step_count = 0
        self._current_phase_index = 1  # 当前阶段索引（market_data 已由 background_worker 发送）
        self._agent_finished_count = 0  # 已完成的 Agent 数量
        self._last_phase_update = time.time()  # 上一次阶段更新时间
        self._thinking_outputs = []  # 收集当前阶段的思考内容
        self._max_thinking_buffer = 3  # 最大缓冲思考条数
        self._cancelled = threading.Event()  # 取消信号
        self._parse_error_count = 0  # 解析错误计数
        self._max_parse_errors = 5  # 最大连续解析错误数

    def cancel(self) -> None:
        """设置取消信号，停止发送消息"""
        self._cancelled.set()
        logger.info("StepCallback 已设置取消信号")

    def __call__(self, *args, **kwargs) -> None:
        """
        CrewAI step callback 函数

        CrewAI executor 在每步执行后调用 step_callback(next_step_output)。
        next_step_output 的类型:
          - List[Tuple[AgentAction, str]]  正常工具调用步骤
          - AgentFinish                    Agent 完成

        由于 Pydantic V1/V2 混合使用，访问 AgentAction 属性时
        可能触发 ValidationError，因此所有属性访问均需 try-except 保护。
        """
        self.step_count += 1
        try:
            if self._cancelled.is_set():
                return

            step_info = args[0] if args else None

            if is_agent_finish(step_info):
                self._handle_agent_finished()
                return

            step_log = self._safe_extract_step_info(step_info)
            agent_role = self._safe_extract_agent_role(step_info)

            if "_Exception" in step_log:
                self._parse_error_count += 1
                if self._parse_error_count >= self._max_parse_errors:
                    logger.warning("连续解析错误达到上限 %d，强制停止", self._max_parse_errors)
                    self._cancelled.set()
                    self.output_queue.put({
                        "task_id": self.task_id,
                        "phase": "error",
                        "phase_description": "分析失败",
                        "content": "❌ LLM 输出格式连续异常，分析无法继续",
                        "is_final": True,
                        "error": "Too many parse errors",
                    })
                    return
            else:
                self._parse_error_count = 0

            str_repr = ""
            try:
                str_repr = str(step_info) if step_info else ""
            except Exception:
                pass
            if "Do I need to use a tool? No" in str_repr or "不需要使用工具" in str_repr:
                self._handle_agent_finished()
                return

            self._thinking_outputs.append(f"🤖 {agent_role}: {step_log}")
            if len(self._thinking_outputs) >= self._max_thinking_buffer:
                content = "\n".join(self._thinking_outputs) + "\n\n"
                self._thinking_outputs = []

                callback_data = {
                    "task_id": self.task_id,
                    "phase": "thinking",
                    "phase_description": f"🤖 {agent_role} 思考中...",
                    "content": content,
                    "is_final": False,
                    "step_count": self.step_count,
                }
                self.output_queue.put(callback_data)
                logger.info("StepCallback: [%s] %s - %s", agent_role, self.step_count, step_log[:100])
            else:
                callback_data = {
                    "task_id": self.task_id,
                    "phase": "thinking",
                    "phase_description": f"🤖 {agent_role} 思考中...",
                    "content": f"🤖 {agent_role}: {step_log}\n\n",
                    "is_final": False,
                    "step_count": self.step_count,
                }
                self.output_queue.put(callback_data)
                logger.info("StepCallback: [%s] %s - %s", agent_role, self.step_count, step_log[:100])
        except Exception as e:
            logger.error("StepCallback 处理异常: %s", e)

    def _handle_agent_finished(self) -> None:
        """处理 Agent 完成事件，发送下一阶段更新信号"""
        if self._cancelled.is_set():
            return

        if self._thinking_outputs:
            content = "\n".join(self._thinking_outputs) + "\n\n"
            self.output_queue.put({
                "task_id": self.task_id,
                "phase": "thinking",
                "phase_description": "整理思考结果...",
                "content": content,
                "is_final": False,
                "step_count": self.step_count,
            })
            self._thinking_outputs = []
        
        self._agent_finished_count += 1
        
        # 如果还有下一个阶段，发送阶段更新
        if self._current_phase_index < len(self._PHASE_FLOW):
            phase_name, phase_desc = self._PHASE_FLOW[self._current_phase_index]
            
            # 添加更详细的阶段开始提示
            phase_details = {
                "market_data": {
                    "icon": "📊",
                    "details": ["获取实时行情数据", "查询历史价格走势", "分析成交量变化", "追踪资金流向"]
                },
                "quantitative": {
                    "icon": "🔍",
                    "details": ["计算均线指标(MA5/MA10/MA20)", "计算相对强弱指标(RSI)", "计算MACD指标", "分析布林带", "识别支撑压力位"]
                },
                "fundamental": {
                    "icon": "📈",
                    "details": ["获取宏观经济数据", "分析行业基本面", "评估政策影响", "整合市场情绪指标", "分析估值水平"]
                },
                "strategy": {
                    "icon": "🎯",
                    "details": ["综合分析市场数据", "制定投资策略", "评估风险收益", "生成投资建议", "撰写分析报告"]
                }
            }
            
            details = phase_details.get(phase_name, {"icon": "⚙️", "details": []})
            details_str = "\n".join([f"  - {item}" for item in details["details"]])
            
            phase_data = {
                "task_id": self.task_id,
                "phase": phase_name,
                "phase_description": phase_desc,
                "content": f"{details['icon']} **{phase_desc}**\n\n分析内容：\n{details_str}\n\n",
                "is_final": False,
                "step_count": self.step_count,
            }
            self.output_queue.put(phase_data)
            logger.info("Agent 完成，发送阶段更新: %s -> %s", self._agent_finished_count, phase_name)
            self._current_phase_index += 1

    def _safe_extract_agent_role(self, step_info: Any) -> str:
        """从 step_info 中安全提取 Agent 角色"""
        try:
            if isinstance(step_info, list) and step_info:
                item = step_info[0]
                if isinstance(item, tuple) and len(item) >= 1:
                    step_info = item[0]

            if hasattr(step_info, "agent"):
                agent = step_info.agent
                role = safe_get_attr(agent, "role")
                if role:
                    return role
                name = safe_get_attr(agent, "name")
                if name:
                    return name
            return "Agent"
        except Exception:
            return "Agent"

    def _safe_extract_step_info(self, step_info: Any) -> str:
        """从 step_info 中安全提取关键信息

        CrewAI executor 传递给 step_callback 的数据格式:
          List[Tuple[AgentAction, str]]  其中 AgentAction 是 Pydantic V1 模型

        由于 Pydantic V1/V2 混合，直接访问 AgentAction 属性可能触发
        ValidationError 或 TypeError，因此所有属性访问均使用 _safe_get_attr。
        """
        try:
            if step_info is None:
                return f"执行步骤 {self.step_count}"

            if isinstance(step_info, list):
                if not step_info:
                    return f"执行步骤 {self.step_count}"
                item = step_info[0]
                if isinstance(item, tuple) and len(item) >= 1:
                    action = item[0]
                    return self._extract_action_info(action)
                return self._safe_extract_step_info(item)

            if is_agent_finish(step_info):
                return "分析完成"

            return self._extract_action_info(step_info)

        except Exception as e:
            logger.error("提取 step_info 失败: %s", e)
            return f"执行步骤 {self.step_count}"

    def _extract_action_info(self, action: Any) -> str:
        """从 AgentAction 对象中提取工具调用信息（安全版本）"""
        tool_name = safe_get_attr(action, "tool")
        tool_input = safe_get_attr(action, "tool_input")
        log_content = safe_get_attr(action, "log")
        thought = ""

        if log_content:
            if "Thought:" in log_content:
                thought = log_content.split("Thought:")[1].split("\n")[0].strip()
                for q in ('"', "'"):
                    if thought.startswith(q) and thought.endswith(q):
                        thought = thought[1:-1]
            if not tool_name and "Action:" in log_content:
                tool_name = log_content.split("Action:")[1].split("\n")[0].strip()
            if not tool_input and "Action Input:" in log_content:
                tool_input = log_content.split("Action Input:")[1].split("\n")[0].strip()

        if not tool_name or not tool_input:
            str_repr = ""
            try:
                str_repr = str(action)
            except Exception:
                pass
            if not tool_name:
                match = re.search(r"tool=[\"']([^\"']+)[\"']", str_repr)
                if match:
                    tool_name = match.group(1)
            if not tool_input:
                match = re.search(r"tool_input=[\"']([^\"']+)[\"']", str_repr)
                if match:
                    tool_input = match.group(1)
            if not thought and "Thought:" in str_repr:
                thought = str_repr.split("Thought:")[1].split("\\n")[0].strip()[:50]

        if tool_name and tool_input:
            clean_input = tool_input.strip().strip('"').strip("'")
            clean_input = clean_input.rstrip("\\n").rstrip("\n")
            if len(clean_input) > 50:
                clean_input = clean_input[:50] + "..."
            return f"📡 调用工具 [{tool_name}] 检索: {clean_input}"

        if tool_name:
            return f"📡 准备调用工具 [{tool_name}]"

        if thought:
            if len(thought) > 50:
                thought = thought[:50] + "..."
            return f"💭 {thought}"

        return f"执行步骤 {self.step_count}"


class CrewRunner:
    """CrewAI 异步执行器"""

    def __init__(self):
        self._task_id: str = ""
        self._step_callback: Optional[StepCallbackHandler] = None
        
    def _safe_kickoff(self, crew, timeout: int = 600, progress_callback=None) -> Any:
        import concurrent.futures

        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(crew.kickoff)

                warning_threshold = int(timeout * 0.8)
                elapsed = 0
                check_interval = 15

                while elapsed < timeout:
                    try:
                        result = future.result(timeout=check_interval)
                        return result
                    except concurrent.futures.TimeoutError:
                        elapsed += check_interval

                        if elapsed >= warning_threshold and progress_callback:
                            progress_callback({
                                "type": "timeout_warning",
                                "message": f"⚠️ 任务执行时间已达 {elapsed} 秒，接近超时阈值 {timeout} 秒",
                                "elapsed": elapsed,
                                "timeout": timeout,
                            })
                            logger.warning("CrewAI 执行超时预警: 已运行 %d 秒，超时阈值 %d 秒", elapsed, timeout)

                if self._step_callback:
                    self._step_callback.cancel()
                logger.error("CrewAI 执行超时 (%d秒)，已发送取消信号", timeout)
                raise TimeoutError(f"CrewAI 执行超时，超过 {timeout} 秒")

        except Exception as e:
            logger.error("_safe_kickoff 异常: %s", e)
            raise

    async def run_stream(
        self,
        etf_code: str,
        risk_level: str = "中等",
        investment_horizon: str = "中期（1-3个月）",
        enhanced: bool = False,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        异步执行 CrewAI 并流式返回结果

        Args:
            etf_code: ETF代码
            risk_level: 风险等级
            investment_horizon: 投资期限
            enhanced: 是否启用增强模式（含巴菲特基本面检查）
        """
        self._task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        output_queue: queue.Queue[Dict[str, Any]] = queue.Queue()
        task_done_event = threading.Event()
        worker_exception: list[Exception | None] = [None]

        def background_worker() -> None:
            """后台线程执行 CrewAI - 包含重试机制和ETF名称强注入"""
            result = None
            final_result = ""

            try:
                # 重试配置
                max_retries = 3
                retry_delay = 5  # 秒
                retry_count = 0

                while retry_count < max_retries:
                    try:
                        logger.info("后台线程启动，ETF: %s enhanced=%s (尝试 %d/%d)", etf_code, enhanced, retry_count + 1, max_retries)

                        # 只在第一次尝试时发送初始化消息
                        if retry_count == 0:
                            mode_tag = "🔬 增强模式（含基本面检查）" if enhanced else "📊 标准模式"
                            output_queue.put({
                                "task_id": self._task_id,
                                "phase": "initializing",
                                "phase_description": f"正在初始化分析引擎 ({mode_tag})...",
                                "content": f"**{mode_tag}**\n\n",
                                "is_final": False
                            })

                            output_queue.put({
                                "task_id": self._task_id,
                                "phase": "market_data",
                                "phase_description": "正在拉取市场数据...",
                                "content": f"📊 正在分析 ETF: {etf_code}\n\n",
                                "is_final": False
                            })

                        # 获取ETF真实名称，防止LLM幻觉
                        etf_name = get_etf_real_name(etf_code)
                        logger.info("ETF代码[%s] 映射名称: %s", etf_code, etf_name)

                        # 将ETF代码和名称组合成完整主题，传递给Crew
                        full_topic = f"{etf_code} {etf_name}"
                        logger.info("ETF完整主题: %s", full_topic)

                        # 根据 enhanced 参数选择普通版或增强版 Crew
                        if enhanced:
                            from crews.etf_crew import create_enhanced_etf_crew
                            crew = create_enhanced_etf_crew(
                                topic=full_topic,
                                user_risk_level=risk_level,
                                investment_horizon=investment_horizon
                            )
                        else:
                            crew = create_etf_crew(
                                topic=full_topic,
                                user_risk_level=risk_level,
                                investment_horizon=investment_horizon
                            )

                        self._step_callback = StepCallbackHandler(output_queue, self._task_id)

                        if hasattr(crew, 'agents'):
                            for agent in crew.agents:
                                if not hasattr(agent, 'step_callback') or agent.step_callback is None:
                                    agent.step_callback = self._step_callback

                        logger.info("StepCallback 已注入到所有 Agent")

                        # 定义进度回调函数，用于超时预警
                        def progress_callback(info):
                            if info.get("type") == "timeout_warning":
                                output_queue.put({
                                    "task_id": self._task_id,
                                    "phase": "warning",
                                    "phase_description": "任务执行超时预警",
                                    "content": f"{info['message']}\n\n",
                                    "is_final": False,
                                    "warning_type": "timeout"
                                })

                        # 执行 CrewAI（带重试和超时监控）
                        result = self._safe_kickoff(crew, progress_callback=progress_callback)
                        if result is None:
                            raise RuntimeError("CrewAI 执行返回空结果")
                        final_result = str(result)
                        break  # 成功，退出重试循环
                        
                    except Exception as e:
                        retry_count += 1
                        error_msg = str(e)
                        logger.error("后台线程异常 (尝试 %d/%d): %s", retry_count, max_retries, error_msg)

                        if isinstance(e, TimeoutError):
                            logger.error("CrewAI 执行超时，不重试")
                            raise

                        if "RemoteProtocolError" in error_msg or "ConnectionError" in error_msg:
                            if retry_count < max_retries:
                                logger.info("等待 %d 秒后重试...", retry_delay)
                                output_queue.put({
                                    "task_id": self._task_id,
                                    "phase": "retry",
                                    "phase_description": f"网络异常，正在重试 ({retry_count}/{max_retries})...",
                                    "content": f"⚠️ 网络异常，{retry_delay}秒后自动重试 ({retry_count}/{max_retries})\n\n",
                                    "is_final": False
                                })
                                time.sleep(retry_delay)
                                continue

                        raise
                
                # 检查是否成功
                if retry_count >= max_retries:
                    raise RuntimeError(f"达到最大重试次数 ({max_retries})")

                output_queue.put({
                    "task_id": self._task_id,
                    "phase": "completed",
                    "phase_description": "分析完成",
                    "content": final_result,
                    "is_final": True
                })

            except Exception as e:
                error_msg = str(e)
                full_traceback_str = traceback.format_exc()
                logger.error("后台线程异常: %s\n%s", error_msg, full_traceback_str)
                worker_exception[0] = e

                output_queue.put({
                    "task_id": self._task_id,
                    "phase": "error",
                    "phase_description": "分析失败",
                    "content": f"❌ 分析过程中发生错误\n\n错误类型: {type(e).__name__}\n\n错误信息: {error_msg}",
                    "is_final": True,
                    "error": error_msg
                })
            finally:
                task_done_event.set()
                logger.info("后台线程结束")

        thread = threading.Thread(target=background_worker, daemon=True)
        thread.start()

        while True:
            try:
                chunk = await asyncio.to_thread(output_queue.get, timeout=300)

                yield chunk

                if chunk.get("is_final", False):
                    break

            except asyncio.TimeoutError:
                logger.warning("队列等待超时")
                yield {
                    "task_id": self._task_id,
                    "phase": "error",
                    "phase_description": "请求超时",
                    "content": "❌ 请求超时，分析任务未在预期时间内完成",
                    "is_final": True,
                    "error": "Timeout"
                }
                break

            except Exception as e:
                logger.error("流式输出异常: %s", e)
                yield {
                    "task_id": self._task_id,
                    "phase": "error",
                    "phase_description": "流式输出失败",
                    "content": f"❌ 流式输出异常: {str(e)}",
                    "is_final": True,
                    "error": str(e)
                }
                break


def get_crew_runner() -> CrewRunner:
    """获取 CrewRunner 实例"""
    return CrewRunner()

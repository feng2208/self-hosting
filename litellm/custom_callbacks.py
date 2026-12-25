import litellm
from litellm._logging import verbose_proxy_logger
from litellm.integrations.custom_logger import CustomLogger

# 需要默认注入的 Gemini 内置工具
DEFAULT_GEMINI_TOOLS = [
    {"googleSearch": {}},
    {"urlContext": {}},
    # {"codeExecution": {}},
]

# 需要生效的 provider
TARGET_PROVIDERS = {"gemini", "vertex_ai"}


class MergeToolsHandler(CustomLogger):
    async def async_pre_call_deployment_hook(self, kwargs: dict, call_type=None):
        # 1. 兼容 Python 3.11+ 的 Enum 取值
        call_type_str = call_type.value if hasattr(call_type, "value") else str(call_type)
        verbose_proxy_logger.debug(
            f"[MergeToolsHandler] triggered: call_type={call_type_str}, model={kwargs.get('model')}"
        )

        if call_type_str not in ("completion", "acompletion"):
            return kwargs

        model = kwargs.get("model", "")
        litellm_params = kwargs.get("litellm_params") or {}

        # 2. 获取真实 provider
        provider = (
            kwargs.get("custom_llm_provider")
            or litellm_params.get("custom_llm_provider")
        )
        if not provider and model:
            try:
                _, provider, _, _ = litellm.get_llm_provider(model=model)
            except Exception:
                provider = None

        # 3. 同时判断 provider 与模型名
        if provider in TARGET_PROVIDERS and "gemini" in model.lower():
            client_tools = kwargs.get("tools") or []
            merged_tools = list(client_tools)

            # 去重合并内置工具
            existing_keys = {
                next(iter(t.keys()))
                for t in merged_tools
                if isinstance(t, dict) and t
            }
            for default_tool in DEFAULT_GEMINI_TOOLS:
                tool_key = next(iter(default_tool.keys()))
                if tool_key not in existing_keys:
                    merged_tools.append(default_tool)

            kwargs["tools"] = merged_tools

            # 若客户端传入了自定义 function 工具，为 Gemini 3+ 自动开启混用支持
            has_custom_fn = any(
                isinstance(t, dict) and t.get("type") == "function"
                for t in client_tools
            )
            if has_custom_fn:
                kwargs.setdefault("include_server_side_tool_invocations", True)

            verbose_proxy_logger.debug(
                f"[MergeToolsHandler] injected tools for provider={provider}, model={model}: {kwargs['tools']}"
            )

        return kwargs


proxy_handler_instance = MergeToolsHandler()

import re


class Filter:
    # 需要删除的标签名称
    TAGS_TO_REMOVE = ("Cite",)

    def clean_text(self, text):
        if not isinstance(text, str):
            return text

        for tag in self.TAGS_TO_REMOVE:
            name = re.escape(tag)

            # 删除自闭合标签，例如 <Cite refs={...}/>
            text = re.sub(rf"<{name}\b[^>]*/\s*>", "", text, flags=re.IGNORECASE)

            # 删除成对标签及其内部内容
            text = re.sub(
                rf"<{name}\b[^>]*>.*?</{name}\s*>",
                "",
                text,
                flags=re.IGNORECASE | re.DOTALL,
            )

        return text

    async def outlet(self, body: dict, __user__: dict = None) -> dict:

        target_id = body.get("id")

        for message in body.get("messages", []):
            if message.get("role") != "assistant":
                continue

            # 只处理当前刚生成的回答
            if target_id and message.get("id") != target_id:
                continue

            # 修改消息 content
            content = message.get("content")

            if isinstance(content, str):
                message["content"] = self.clean_text(content)

            elif isinstance(content, list):
                for part in content:
                    if isinstance(part, dict):
                        if isinstance(part.get("text"), str):
                            part["text"] = self.clean_text(part["text"])

            # 修改实际用于显示的 output
            for item in message.get("output") or []:
                if item.get("type") != "message":
                    continue

                for part in item.get("content") or []:
                    if part.get("type") in ("output_text", "text") and isinstance(
                        part.get("text"), str
                    ):
                        part["text"] = self.clean_text(part["text"])

        return body

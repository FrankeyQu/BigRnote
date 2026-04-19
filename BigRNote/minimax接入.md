> ## Documentation Index
> Fetch the complete documentation index at: https://platform.minimaxi.com/docs/llms.txt
> Use this file to discover all available pages before exploring further.

# 快速接入

> 快速了解 Token Plan 订阅及接入

## 开始使用

<Steps>
  <Step title="订阅编程套餐">
    访问 [订阅 Token Plan](https://platform.minimaxi.com/subscribe/token-plan) 选择最适合您的套餐
  </Step>

  <Step title="获取 API Key">
    访问 [接口密钥 > 创建 Token Plan Key](https://platform.minimaxi.com/user-center/basic-information/interface-key) 获取 **API Key**

    <Callout icon="album" color="#A8A8A8" iconType="regular">
      重要提示：

      * 此 API Key 为 **Token Plan** 专属，和按量计费 API Key 并不互通。
      * 此 API Key 仅在您订阅 **Token Plan** 有效期内有效。
      * 请妥善保存您的 API Key ，建议将其导出为环境变量或保存到配置文件
    </Callout>
  </Step>

  <Step title="测试 API 调用（可选）">
    通过 Anthropic API 兼容，快速测试 **MiniMax M2.7**

    **1. 安装 Anthropic SDK**

    <CodeGroup>
      ```bash Python theme={null}
      pip install anthropic
      ```

      ```bash Node.js theme={null}
      npm install @anthropic-ai/sdk
      ```
    </CodeGroup>

    **2. 配置环境变量**

    ```bash theme={null}
    export ANTHROPIC_BASE_URL=https://api.minimaxi.com/anthropic
    export ANTHROPIC_API_KEY=${YOUR_API_KEY}
    ```

    **3. 调用 API**

    ```python Python theme={null}
    import anthropic

    client = anthropic.Anthropic()

    message = client.messages.create(
        model="MiniMax-M2.7",
        max_tokens=1000,
        system="You are a helpful assistant.",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Hi, how are you?"
                    }
                ]
            }
        ]
    )

    for block in message.content:
        if block.type == "thinking":
            print(f"Thinking:\n{block.thinking}\n")
        elif block.type == "text":
            print(f"Text:\n{block.text}\n")
    ```
  </Step>

  <Step title="接入 AI 编程工具">
    您可参考以下内容选择您常用的 AI 编程工具，体验最新 **MiniMax M2.7** 模型能力

    <Columns cols={3}>
      <Card title="Claude Code" icon="sparkles" href="/token-plan/claude-code" arrow="true" />

      <Card title="Cursor" icon="mouse-pointer" href="/token-plan/cursor" arrow="true" />

      <Card title="Trae" icon="layers" href="/token-plan/trae" arrow="true" />
    </Columns>

    <Columns cols={3}>
      <Card title="OpenCode" icon="folder-open" href="/token-plan/opencode" arrow="true" />

      <Card title="Kilo Code" icon="zap" href="/token-plan/kilo-code" arrow="true" />

      <Card title="Cline" icon="code" href="/token-plan/cline" arrow="true" />
    </Columns>

    <Columns cols={3}>
      <Card title="Roo Code" icon="rocket" href="/token-plan/roo-code" arrow="true" />

      <Card title="Grok CLI" icon="terminal" href="/token-plan/grok-cli" arrow="true" />

      <Card title="Codex CLI" icon="file-code" href="/token-plan/codex-cli" arrow="true" />
    </Columns>

    <Columns cols={3}>
      <Card title="Droid" icon="bot" href="/token-plan/droid" arrow="true" />
    </Columns>
  </Step>
</Steps>

## 接入 MCP

快速接入 **Token Plan MCP**，获取 **图片理解** 和 **网络搜索** 能力

<Card title="MCP 使用指南" icon="plug" href="/token-plan/mcp-guide" arrow="true">
  了解如何配置和使用 Token Plan MCP
</Card>

## 最佳实践

快速查看 MiniMax M2.7 使用技巧及实践案例

<Columns cols={2}>
  <Card title="M2.7 使用技巧" icon="lightbulb" href="/token-plan/best-practices" arrow="true">
    掌握 M2.7 模型的高效使用方法和技巧
  </Card>

  <Card title="Mini Agent" icon="bot" href="/token-plan/mini-agent" arrow="true">
    使用 M2.7 构建 Agent
  </Card>
</Columns>

> ## Documentation Index
> Fetch the complete documentation index at: https://platform.minimaxi.com/docs/llms.txt
> Use this file to discover all available pages before exploring further.

# MiniMax CLI 

> [mmx-cli](https://github.com/MiniMax-AI/cli)：一句话，帮你的 Agent 助手用上 MiniMax

对于Token Plan 用户，不用写一行代码，帮助你的 Agent 拥有 MiniMax 的全部多模态能力：视频生成、语音合成、音乐创作、编程，都可以在 OpenClaw, Claude Code 等AI助手中直接调用。

如果仍想通过 API 直接调用，作为开发者自行集成，另外详见 [API 文档](https://platform.minimaxi.com/docs/api-reference/api-overview)。

### 安装 CLI

<Tabs>
  <Tab title="通过Agent安装">
    请将以下提示词复制给你的AI Agent（OpenClaw、Claude Code、Cursor、MaxClaw、AutoClaw、KimiClaw、TRAE、OpenCode等）, 它会引导你添加API Key并完成安装：

    ```text theme={null}
    帮我安装 MiniMax CLI：https://github.com/MiniMax-AI/cli
    ```
  </Tab>

  <Tab title="手动安装">
    <Steps>
      <Step title="安装 MMX-CLI">
        在终端运行以下命令完成全局安装：

        ```bash theme={null}
        npm install -g mmx-cli
        ```
      </Step>

      <Step title="登录 API Key">
        使用 API Key 完成鉴权（请将 `sk-xxxxx` 替换为你的 Key）：

        ```bash theme={null}
        mmx auth login --api-key sk-xxxxx
        ```
      </Step>
    </Steps>
  </Tab>
</Tabs>

### 调用 CLI

<Tabs>
  <Tab title="通过Agent调用">
    **文本 · 四言诗**

    输入（Agent指令）：
    `帮我用minimax生成一首关于AI的4言诗`

    输出：
    算力无垠，星火相连；<br />智能如海，梦随光年

    ***

    **视频 · [Hailuo 2.3](https://minimaxi.com/news/minimax-hailuo-23)**

    输入（Agent指令）：
    `生成一段视频：夕阳下，一只猫坐在窗边望向远方`

    输出：

    <video src="https://filecdn.minimax.chat/public/84768d5d-354f-408f-b63f-56c5cee3e969.mp4" controls={true} style={{width: '50%', borderRadius: '8px'}} />

    ***

    **音乐 · [Music 2.6](https://platform.minimaxi.com/docs/api-reference/music-generation)**

    输入（Agent指令）：
    `生成一首轻快爵士风格的歌曲，主题是夏天的海边`

    输出：

    <video src="https://filecdn.minimax.chat/public/87ac4e17-085e-4899-b59c-c7ee082525ab.mp3" controls={true} className="audio-container" style={{width: '50%'}} />

    ***

    **语音 · [Speech 2.8](https://minimaxi.com/news/minimax-speech-26)**

    输入（Agent指令）：
    `用温柔女声音朗读：欢迎使用 MiniMax Token Plan, 订阅 Token Plan 后，让你的 Agent 拥有全模态能力，生成视频、音乐、语音和图片。`

    输出：

    <video src="https://filecdn.minimax.chat/public/bc984f52-ab54-4c4e-b410-713ff4cdbfdc.mp3" controls={true} className="audio-container" style={{width: '50%'}} />

    ***

    **图片 · Image 01**

    输入（Agent指令）：
    `生成一张赛博朋克风格的城市夜景图，16:9 比例`

    输出：

    <img src="https://filecdn.minimax.chat/public/94db816d-016e-4fc5-8913-b1a6a4935aad.jpeg" style={{width: '50%', borderRadius: '8px'}} />

    生成的文件会保存在当前目录下的 `minimax-output/` 文件夹中，推荐在 Agent 结果下直接展示生成内容。
  </Tab>

  <Tab title="手动调用">
    **文本 · 四言诗**

    输入（命令行指令）：
    `mmx text chat --message "帮我生成一首关于AI的4言诗"`

    输出：
    算力无垠，星火相连；<br />智能如海，梦随光年

    ***

    **视频 · [Hailuo 2.3](https://minimaxi.com/news/minimax-hailuo-23)**

    输入（命令行指令）：
    `mmx video generate --prompt "夕阳下，一只猫坐在窗边望向远方"`

    输出：

    <video src="https://filecdn.minimax.chat/public/84768d5d-354f-408f-b63f-56c5cee3e969.mp4" controls={true} style={{width: '50%', borderRadius: '8px'}} />

    ***

    **音乐 · [Music 2.6](https://platform.minimaxi.com/docs/api-reference/music-generation)**

    输入（命令行指令）：
    `mmx music generate --prompt "轻快爵士风格的歌曲，主题是夏天的海边" --out jazz-summer.mp3`

    输出：

    <video src="https://filecdn.minimax.chat/public/87ac4e17-085e-4899-b59c-c7ee082525ab.mp3" controls={true} className="audio-container" style={{width: '50%'}} />

    ***

    **语音 · [Speech 2.8](https://minimaxi.com/news/minimax-speech-26)**

    输入（命令行指令）：
    `mmx speech synthesize --text "欢迎使用 MiniMax Token Plan, 订阅 Token Plan 后，让你的 Agent 拥有全模态能力，生成视频、音乐、语音和图片" --out voiceover.mp3`

    输出：

    <video src="https://filecdn.minimax.chat/public/bc984f52-ab54-4c4e-b410-713ff4cdbfdc.mp3" controls={true} className="audio-container" style={{width: '50%'}} />

    ***

    **图片 · Image 01**

    输入（命令行指令）：
    `mmx image "赛博朋克风格的城市夜景，16:9"`

    输出：

    <img src="https://filecdn.minimax.chat/public/94db816d-016e-4fc5-8913-b1a6a4935aad.jpeg" style={{width: '50%', borderRadius: '8px'}} />
  </Tab>
</Tabs>

### CLI 面板

<Note title="查看CLI 面板" type="info">
  <div>
    <p>在命令行输入 `mmx`，即可打开CLI面板，快速了解 MMX-CLI 的主要功能和用量信息</p>

    <img src="https://filecdn.minimax.chat/public/794d134a-58ff-4c32-91bf-19481edf59a9.jpeg" style={{borderRadius: '8px', marginTop: '12px', maxWidth: '100%'}} alt="MMX-CLI 登录成功界面示意图" />

    <ul style={{marginTop: '12px'}}>
      <li><strong>resources：</strong> 当前可用的调用资源类型</li>
      <li><strong>flags：</strong> 支持在命令后加的参数/选项</li>
      <li><strong>用量信息：</strong> 剩余额度与配额概览</li>
      <li><strong>帮助入口：</strong> 使用方法说明</li>
    </ul>
  </div>
</Note>

***

## 能力概览

MMX-CLI 在终端内提供统一的命令入口，覆盖文本、图像、视频、语音、音乐、视觉理解与网络检索等能力：

| 能力     | 说明                      |
| ------ | ----------------------- |
| **文本** | 多轮对话、流式输出、系统提示词、JSON 输出 |
| **图像** | 文生图，支持宽高比与批量生成          |
| **视频** | 异步视频生成，支持任务查询与下载        |
| **语音** | 文字转语音（TTS），支持多音色与流式输出   |
| **音乐** | 文生音乐，支持歌词模式与纯音乐模式       |
| **视觉** | 图像理解，支持本地文件、URL、文件 ID   |
| **搜索** | 内置网络检索                  |

***

### 不同模态的用量

对于不同的 token plan 的不同模态的用量，请见：[Token Plan](https://platform.minimaxi.com/docs/guides/pricing-token-plan)

***

# 📖 Typing-Flow (沉浸式多语言打字练习平台) - 项目开发计划

## 一、 项目概要与设计哲学

本项目致力于开发一款零延迟、沉浸式、跨平台的外语打字练习应用。
**核心设计哲学：**
1. **稳健推进与模块化解耦：** 前端状态机、音频调度引擎、后端数据管线完全解耦，确保各模块可独立测试与迭代。
2. **防御性工程与本地化：** 数据预处理管线必须包含防御性代码。外部 API（如 Edge-TTS、翻译服务）的请求结果必须全量持久化为本地文件（JSON/SQLite），坚决解耦运行时应用与外部网络的强依赖。
3. **极致性能体验：** 采用基于 `AudioContext` 的内存级预加载，实现物理按键到声音反馈的绝对零延迟。

---

## 二、 核心技术栈选型

* **前端 (视图与状态)：** Vue 3 (Composition API) + TypeScript + Vite
* **前端 (状态管线)：** Pinia (严格按 Chunk 和 Sentence 管理打字状态与用户设置)
* **前端 (音频引擎)：** Web Audio API (二进制流内存解码与瞬时打断)
* **数据处理与基建 (Python)：** Python 3 + FastAPI + SQLite3 + `spaCy`/`NLTK` (分词与停用词) + `edge-tts`
* **后续跨端容器：** Tauri (Rust) - 用于构建轻量级本地桌面端 (暂时不考虑，先做网页版demo)

---

## 三、 核心数据模型规范 (Data Schema)

### 3.1 预处理阶段本地持久化 (防御性管线)
所有通过 Python 预处理的数据，必须**全量保存至本地**
* `database/dictionary.db`: 存放离线 ECDICT 词典及基础词汇表（Stop Words）。
* `assets/chunks/`: 生成的结构化 JSON 数据块。

### 3.2 核心 Chunk 结构规范 (前端消费格式)
```json
{
  "bookId": "book_001",
  "chunkIndex": 1,
  "sentences": [
    {
      "sentenceId": "s_01",
      "originalText": "It is a truth...",
      "audioUrl": "/static/audio/s_01.mp3",
      "words": [
        {
          "id": "w_01",
          "text": "It",
          "suffix": " ",
          "isBasic": true,
          "translation": null,
          "audioUrl": "/static/audio/word_it.mp3"
        },
        {
          "id": "w_04",
          "text": "truth",
          "suffix": " ",
          "isBasic": false,
          "translation": "真理",
          "phonetic": "/truːθ/",
          "audioUrl": "/static/audio/word_truth.mp3"
        }
      ]
    }
  ]
}

## 核心架构决策：音频存储与缓存策略 (TTS Caching Strategy)

针对多语言发音产生的海量零碎音频文件（如数万个单词的高频调用），本项目坚决避免在前端实施“过度工程”，摒弃在网页端手动维护 IndexedDB/LocalStorage 的重型方案，采取**“顺其自然、按端演进、三层分级缓存”**的轻量化策略。

### 1. 存储体积与网络评估
* **单文件均值：** 单个单词的 Edge-TTS 音频（低码率 MP3 格式）通常在 5KB - 12KB 之间。
* **总量预估：** 20,000 个单词的总音频体积约为 **200 MB**。
* **加载策略：** 严禁在应用初始化时一次性拉取海量音频。采取**“被动累积 (Lazy Caching)”**策略，依靠用户日常真实的打字进度，在数周内自然完成本地缓存沉淀，避免网络拥塞和接口封控。

### 2. 三层分级缓存架构
为了实现“打字零延迟”与“前端极轻量”的完美平衡，音频数据的流转遵循以下三层设计：

* **第一层：内存缓冲池 (Memory Cache) —— 负责零延迟交互**
  * **适用场景：** Web MVP 及所有后续版本。
  * **底层机制：** 前端基于 Web Audio API (`AudioContext`)，仅在后台静默预读当前区块（Chunk）未来 10 个单词的音频流。数据解码为二进制后驻留在 JavaScript 的 `Map` 内存中。
  * **作用：** 实现键盘敲击瞬间的极速响应与旧音频的瞬间切断。单词完成后，主动释放内存，杜绝内存泄漏。

* **第二层：浏览器原生缓存 (HTTP Disk Cache) —— 负责网页端持久化**
  * **适用场景：** Web MVP 阶段的唯一持久化方案。
  * **底层机制：** 后端 FastAPI 服务在返回音频流时，强制植入强缓存响应头 `Cache-Control: public, max-age=31536000`。
  * **作用：** 巧妙利用浏览器底层的文件系统与 LRU（最近最少使用）淘汰算法。用户遇到过的单词音频会自动沉淀在电脑硬盘的浏览器缓存区，再次遇到时直接秒读硬盘，零网络消耗且零前端开发成本。

* **第三层：本地真实文件系统 (Local File System) —— 负责桌面端断网运行**
  * **适用场景：** 阶段二（Tauri 独立桌面客户端包）。
  * **底层机制：** 当项目装载至 Tauri 外壳后，利用 Rust 的系统级文件权限。
  * **作用：** 支持将 200MB 的基础语音包直接随应用打包，或允许用户将预处理好的 MP3 文件直接写入 `AppData` 等系统本地目录，实现真正的 100% 离线断网运行。


四、 冲刺计划与任务拆解 (Sprint Schedule)
团队采用模块化并行开发模式，以实现进度的稳步推进。

🚀 Sprint 1: 防御性数据管线与基础服务构建
目标：跑通数据预处理，实现外部依赖的解耦与本地化落地。

[Task 1.1] 语料解析与清洗脚本 (Python)

引入基础词汇表（Stop Words）初中基础词汇，建立 isBasic 判定逻辑。
以“"/mnt/vdb/qwt/typewriter/books/Project Hail Mary (Andy Weir) (z-library.sk, 1lib.sk, z-lib.sk).epub"” 此书为例
精准切分单词（text）与符号（suffix）。

[Task 1.2] 防御性 TTS 音频提取

编写 Python 脚本调用 edge-tts 批量生成音频。

[防御代码要求] 加入重试机制、错误日志、和限流控制，确保网络异常时脚本能从断点恢复，最终所有 .mp3 必须保存到本地目录。

[Task 1.3] 本地数据库与 Chunk 打包

将 ECDICT 存入 SQLite 并建立索引。

按 50 词/块的粒度，将解析后的“句子-单词”嵌套结构导出为本地 JSON 静态文件或存入 SQLite Book_Chunks 表。

[Task 1.4] FastAPI 静态网关

搭建极简的本地服务，对外提供 Chunk 分页获取和本地 MP3 流的读取。

🚀 Sprint 2: 前端核心状态机与内存级音频引擎
目标：实现零延迟敲击体验，打通前端基础打字闭环。

[Task 2.1] Pinia 状态树设计 (Type Definition)

定义 ChunkState (当前与下一块)、TypingState (当前行、当前单词索引、已输入字符)。

[Task 2.2] 打字逻辑控制器

监听 keydown，拦截功能键，仅放行有效字母。

实现校验逻辑：正确则指针累加；错误则瞬间清空当前单词 typed 缓冲。

实现自动跳过 suffix 逻辑。

[Task 2.3] Web Audio API 调度引擎开发

封装 TypingAudioPlayer 类，维护 Map<string, AudioBuffer>。

后台预读： 提取未来 10 个词的 audioUrl 进行 fetch 请求与内存 decodeAudioData。

零延迟打断： 按下正确首字母时，执行 currentSource.stop() 后瞬间 start() 新音频。

🚀 Sprint 3: 用户体验打磨、设置扩展与跨端预研
目标：引入高级控制选项，完善视觉反馈，评估打包方案。

[Task 3.1] 全局设置中心 (Settings Store)

增加 audioMode: word (单词模式), sentence (整句模式), muted (静音)。

增加 hideTranslation: 控制 isBasic=false 单词的中文显示（实现 CSS 毛玻璃 blur 效果）。

[Task 3.2] 动态音频策略路由

根据 audioMode 拦截发音：整句模式仅在句子首字母触发时播放句子音频，忽略单词音频。

单词模式下，自动忽略 isBasic=true 词汇的发音。

[Task 3.3] 沉浸式 UI 与微交互

实现当前单词高亮放大。

实现输错瞬间的 Error Shake (CSS左右抖动) 与瞬时标红动画。

实现 Chunk 切换时的无缝静默预加载与视图平滑更新。

[Task 3.4] Tauri 架构验证 (DevOps)

配置 Vite 打包流，初始化 Tauri (Rust) 环境。

将现有的静态构建产物装载至 Tauri，测试本地读取 JSON 文件的可行性。

五、 质量保证与交付标准 (Definition of Done)
防灾演练通过： 即使切断公网网络，本地启动服务后，应用依然能流畅完成已解析书籍的打字和发音。

体验达标： 任何字母打错时，状态重置时间 < 10ms，视觉抖动反馈清晰。

性能达标： Web Audio API 内存缓冲池维持稳定，无内存泄漏（打过的单词需执行 audioBufferMap.delete）。首字母按下到发音延迟 < 50ms (人耳无法察觉的延迟)。

四、 冲刺计划与任务拆解 (Sprint Schedule)
团队采用模块化并行开发模式，以实现进度的稳步推进。

🚀 Sprint 1: 防御性数据管线与基础服务构建
目标：跑通数据预处理，实现外部依赖的解耦与本地化落地。

[Task 1.1] 语料解析与清洗脚本 (Python)

引入基础词汇表（Stop Words），建立 isBasic 判定逻辑。

精准切分单词（text）与符号（suffix）。

[Task 1.2] 防御性 TTS 音频提取

编写 Python 脚本调用 edge-tts 批量生成音频。

[防御代码要求] 加入重试机制、错误日志、和限流控制，确保网络异常时脚本能从断点恢复，最终所有 .mp3 必须保存到本地目录。

[Task 1.3] 本地数据库与 Chunk 打包

将 ECDICT 存入 SQLite 并建立索引。

按 50 词/块的粒度，将解析后的“句子-单词”嵌套结构导出为本地 JSON 静态文件或存入 SQLite Book_Chunks 表。

[Task 1.4] FastAPI 静态网关

搭建极简的本地服务，对外提供 Chunk 分页获取

🚀 Sprint 2: 前端核心状态机与内存级音频引擎
目标：实现零延迟敲击体验，打通前端基础打字闭环。

[Task 2.1] Pinia 状态树设计 (Type Definition)

定义 ChunkState (当前与下一块)、TypingState (当前行、当前单词索引、已输入字符)。

[Task 2.2] 打字逻辑控制器

监听 keydown，拦截功能键，仅放行有效字母。

实现校验逻辑：正确则指针累加；错误则瞬间清空当前单词 typed 缓冲。

实现自动跳过 suffix 逻辑。

[Task 2.3] Web Audio API 调度引擎开发

封装 TypingAudioPlayer 类，维护 Map<string, AudioBuffer>。

后台预读： 提取未来 10 个词的 audioUrl 进行 fetch 请求与内存 decodeAudioData。

零延迟打断： 按下正确首字母时，执行 currentSource.stop() 后瞬间 start() 新音频。

🚀 Sprint 3: 用户体验打磨、设置扩展与跨端预研
目标：引入高级控制选项，完善视觉反馈，评估打包方案。

[Task 3.1] 全局设置中心 (Settings Store)

增加 audioMode: word (单词模式), sentence (整句模式), muted (静音)。

增加 hideTranslation: 控制 isBasic=false 单词的中文显示（实现 CSS 毛玻璃 blur 效果）。

[Task 3.2] 动态音频策略路由

根据 audioMode 拦截发音：整句模式仅在句子首字母触发时播放句子音频，忽略单词音频。

单词模式下，自动忽略 isBasic=true 词汇的发音。

[Task 3.3] 沉浸式 UI 与微交互

实现当前单词高亮放大。

实现输错瞬间的 Error Shake (CSS左右抖动) 与瞬时标红动画。

实现 Chunk 切换时的无缝静默预加载与视图平滑更新。

[Task 3.4] Tauri 架构验证 (DevOps)

配置 Vite 打包流，初始化 Tauri (Rust) 环境。

将现有的静态构建产物装载至 Tauri，测试本地读取 JSON 文件的可行性。

五、 质量保证与交付标准 (Definition of Done)
防灾演练通过： 即使切断公网网络，本地启动服务后，应用依然能流畅完成已解析书籍的打字和发音。

体验达标： 任何字母打错时，状态重置时间 < 10ms，视觉抖动反馈清晰。

性能达标： Web Audio API 内存缓冲池维持稳定，无内存泄漏（打过的单词需执行 audioBufferMap.delete）。首字母按下到发音延迟 < 50ms (人耳无法察觉的延迟)。


前期：纯网页 Demo 阶段 (Web MVP)

界面与交互： Vue 3

打字数据管理： Pinia（在这个阶段就要重度使用了）

开发环境与网页打包： Vite

产出物： 一个可以在浏览器里流畅运行打字、能用 Web Speech API 发音的网页。你可以直接发个链接给朋友试玩。
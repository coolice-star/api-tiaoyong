# 🤖 通义千问 AI 平台

基于阿里云百炼平台（DashScope）的一站式 AI 创作平台，使用 Python Flask 作为后端，原生 HTML/CSS/JavaScript 构建前端界面。

## ✨ 功能特性

### 💬 文本对话
- 与通义千问进行智能对话
- **流式输出** - AI回复逐字显示，体验更流畅
- **上下文记忆** - 支持多轮对话，理解上下文
- **系统提示词** - 自定义AI角色和行为规则
- **参数可调** - 前端实时调整Temperature、Max Tokens、Top P

### 🎨 图片生成
- 基于文字描述生成精美图片
- 模型：**qwen-image-plus**
- 支持多种尺寸：512x512、1024x1024、竖版、横版
- 支持多种风格：写实、卡通、油画、水彩、素描、动漫
- 智能改写提示词，生成效果更好
- 图片历史记录管理

### 🎬 视频生成
- 基于文字描述生成动态视频
- 模型：**wan2.5-t2v-preview**
- 支持5秒/10秒时长
- 支持480P/720P/1080P分辨率
- 自动配音功能
- 异步任务处理，实时查询进度
- 视频历史记录管理

### 🎯 其他特性
- 📱 响应式布局，支持移动端
- 🎭 现代化UI设计，流畅的动画效果
- 🌐 前后端分离，RESTful API
- 📋 完整的接口文档

## 快速开始

### 1. 前置要求
- Python 3.8 或更高版本
- 阿里云百炼平台API Key（[获取地址](https://bailian.console.aliyun.com/)）

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

或手动安装：
```bash
pip install flask dashscope
```

### 3. 配置API Key

打开 `app.py` 文件，找到第14行，将API Key替换为你自己的密钥：

```python
dashscope.api_key = 'sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'
```

或者设置环境变量：
```bash
# Windows
set DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Linux/Mac
export DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 4. 运行应用

```bash
python app.py
```

启动成功后，在浏览器中访问：
```
http://127.0.0.1:5000
```

## 项目结构

```
学习开放平台Api的调用/
├── app.py                 # Flask后端服务
├── templates/
│   └── index.html        # 前端页面
├── requirements.txt      # 依赖清单
├── README.md            # 项目说明
└── 参考文档.md          # API调用参考文档
```

## API接口说明

### POST /api/chat/stream（推荐使用）
流式对话接口，支持实时返回AI回复

**请求体：**
```json
{
  "messages": [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好！"},
    {"role": "user", "content": "介绍一下你自己"}
  ],
  "params": {
    "temperature": 0.7,
    "max_tokens": 2048,
    "top_p": 0.9
  }
}
```

**响应格式（SSE - Server-Sent Events）：**
```
data: 我是
data: 通义千问
data: ，一个
data: 大语言模型
data: [DONE]
```

### POST /api/chat
非流式对话接口（兼容旧版）

**请求体：**
```json
{
  "messages": [{"role": "user", "content": "你好"}],
  "params": {"temperature": 0.7, "max_tokens": 2048}
}
```

**成功响应：**
```json
{
  "success": true,
  "reply": "你好！我是通义千问，有什么可以帮助你的吗？"
}
```

### GET /api/health
健康检查接口

**响应：**
```json
{
  "status": "ok",
  "message": "服务运行正常"
}
```

## 常见问题

### 1. API Key错误
**错误信息：** `Invalid API Key`

**解决方法：**
- 检查API Key是否正确复制（无多余空格）
- 确认API Key未过期
- 在控制台重新生成新的API Key

### 2. 模块未找到
**错误信息：** `ModuleNotFoundError: No module named 'dashscope'`

**解决方法：**
```bash
pip install dashscope
```

### 3. 免费额度用完
**错误信息：** `Insufficient Quota`

**解决方法：**
- 登录百炼控制台查看额度
- 充值或等待免费额度重置

### 4. 端口被占用
**错误信息：** `Address already in use`

**解决方法：**
修改 `app.py` 中的端口号（第60行）：
```python
app.run(host='127.0.0.1', port=5001, debug=True)
```

## 技术栈

- **后端：** Python 3.8+ / Flask 3.0
- **AI模型：** 阿里云通义千问（qwen-turbo）
- **前端：** HTML5 / CSS3 / 原生JavaScript
- **HTTP请求：** Fetch API

## 使用说明

### 🎭 设置系统提示词

**系统提示词（System Prompt）**可以定义AI的角色、行为规则和回答风格：

1. 点击右上角 **⚙️ 设置** 按钮
2. 在"系统提示词"区域：
   - **快速使用预设**：点击预设按钮（编程专家、文案高手、翻译官、教师）
   - **自定义**：在文本框输入自己的系统提示词

**示例系统提示词：**
```
你是一个专业的Python编程助手，擅长解决代码问题。
你的回答要简洁明了，代码要有详细注释。
遇到复杂问题时，会提供完整的解决方案和最佳实践。
```

### 💬 设置用户提示词前缀

**用户提示词前缀**会在每次发送消息时自动添加到输入前：

1. 在设置面板的"用户提示词前缀"区域输入
2. 例如设置：`请用简洁的语言回答：`
3. 你输入："什么是AI？" 
4. 实际发送："请用简洁的语言回答：什么是AI？"

### 🎛️ 调整模型参数
1. 点击右上角的 **⚙️ 设置** 按钮
2. 在"模型参数"区域调整：
   - **Temperature（温度）**：0-1，控制回答随机性
     - 值越小（如0.1）：回答越严谨、确定
     - 值越大（如0.9）：回答越有创意、多样
   - **Max Tokens（最大长度）**：100-4000，限制回答字数
   - **Top P（核采样）**：0-1，控制词汇选择范围
3. 所有设置会自动保存到浏览器LocalStorage

### 💬 多轮对话
- 应用会自动记住对话历史
- 可以进行连续的上下文对话
- 点击右上角 **🗑️ 清空对话** 可重置对话历史

### 🔄 流式输出
- AI回复会逐字显示，体验更流畅
- 回复时会显示打字光标效果
- 支持长文本的实时渲染

## 自定义配置

### 修改模型版本
在 `app.py` 中可以修改模型版本（第55行和第94行）：

```python
model='qwen-turbo'    # 免费版，适合日常使用
# model='qwen-plus'   # 增强版，更强能力
# model='qwen-max'    # 旗舰版，最强性能
```

### 修改UI样式
前端样式都在 `templates/index.html` 的 `<style>` 标签中，可以自由修改：
- 渐变色：修改 `linear-gradient` 的颜色值
- 圆角：修改 `border-radius` 值
- 字体：修改 `font-family` 属性

## 许可证

本项目仅供学习和研究使用。

## 联系方式

如有问题，请参考 `参考文档.md` 或查看[阿里云百炼文档](https://help.aliyun.com/zh/model-studio/)。


# Qwen Image 2.0 Pro 菜品图片生成工具

基于阿里云百炼（DashScope）`qwen-image-2.0-pro-2026-06-22` 模型开发的餐饮菜品图片生成工具。

本项目使用一张参考菜品图片，通过输入新的菜品名称，让 Qwen Image 2.0 Pro 根据参考图片的构图、拍摄角度、光影和视觉风格，生成新的菜品图片。

项目提供三种使用方式：

1. 命令行单张生成
2. 命令行批量生成
3. 浏览器 Web 界面批量生成

---

## 一、项目功能

### 1. 根据参考图片生成新菜品

例如：

参考图片：

```text
input/001.jpg
```

输入：

```text
西红柿鸡蛋盖浇饭
```

程序生成：

```text
output/西红柿鸡蛋盖浇饭.jpg
```

---

### 2. 支持批量生成

可以一次输入多个菜品：

```text
西红柿鸡蛋盖浇饭，土豆牛肉盖浇饭，土豆丝肉片盖浇饭
```

也支持：

```text
西红柿鸡蛋盖浇饭, 土豆牛肉盖浇饭, 土豆丝肉片盖浇饭
```

或者：

```text
西红柿鸡蛋盖浇饭
土豆牛肉盖浇饭
土豆丝肉片盖浇饭
```

支持的分隔符：

- 中文逗号 `，`
- 英文逗号 `,`
- 中文顿号 `、`
- 中文分号 `；`
- 英文分号 `;`
- 换行

所有菜品使用同一张参考图片。

---

### 3. 已生成图片自动跳过

如果：

```text
output/土豆牛肉盖浇饭.jpg
```

已经存在，再次执行批量生成时，程序会自动跳过该菜品，不重复调用 API。

因此项目具有基础的断点续跑能力。

---

## 二、项目结构

推荐项目结构：

```text
qwen-image/
│
├── .env
├── .gitignore
├── README.md
├── requirements.txt
│
├── run.py
├── app.py
├── main.py
│
├── input/
│   └── 001.jpg
│
└── output/
    ├── 西红柿鸡蛋盖浇饭.jpg
    ├── 土豆牛肉盖浇饭.jpg
    └── 土豆丝肉片盖浇饭.jpg
```

其中：

### `run.py`

最初版本。

命令行运行。

一次生成一个菜品。

使用方式：

```bash
python run.py
```

程序会要求输入：

```text
参考图片名称：
```

例如：

```text
001.jpg
```

然后输入：

```text
西红柿鸡蛋盖浇饭
```

程序生成：

```text
output/西红柿鸡蛋盖浇饭.jpg
```

---

### `app.py`

命令行批量生成版本。

一次可以输入多个菜品。

运行：

```bash
python app.py
```

例如输入：

```text
参考图片：
001.jpg
```

然后输入：

```text
西红柿鸡蛋盖浇饭，土豆牛肉盖浇饭，土豆丝肉片盖浇饭
```

程序会依次生成：

```text
output/
├── 西红柿鸡蛋盖浇饭.jpg
├── 土豆牛肉盖浇饭.jpg
└── 土豆丝肉片盖浇饭.jpg
```

---

### `main.py`

浏览器版本。

使用 Gradio 创建 Web UI。

运行：

```bash
python main.py
```

启动后浏览器访问：

```text
http://127.0.0.1:7860
```

如果程序配置了：

```python
inbrowser=True
```

程序启动后会自动打开浏览器。

浏览器版本支持：

- 选择参考图片
- 输入多个菜品
- 批量生成
- 实时显示生成状态
- 实时显示生成结果
- 自动跳过已经生成的图片

---

## 三、环境要求

推荐：

```text
Python 3.11+
```

本项目开发环境使用 Python 3.11。

推荐使用 `uv` 管理 Python 虚拟环境。

---

## 四、安装

### 1. 创建虚拟环境

如果使用 `uv`：

```bash
uv venv
```

激活：

macOS / Linux：

```bash
source .venv/bin/activate
```

Windows：

```powershell
.venv\Scripts\activate
```

---

### 2. 安装依赖

```bash
uv pip install -r requirements.txt
```

如果不使用 `uv`，也可以：

```bash
pip install -r requirements.txt
```

---

## 五、配置 API Key

项目使用阿里云百炼 API。

在项目根目录创建：

```text
.env
```

内容：

```env
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
```

将：

```text
sk-xxxxxxxxxxxxxxxxxxxxxxxx
```

替换成自己的百炼 API Key。

---

## 六、input 和 output 文件夹

### 是否需要自己创建？

**不需要。**

程序启动时会自动创建：

```text
input/
output/
```

相关代码：

```python
INPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)
```

因此即使刚刚从 Git 仓库 Clone 下来，项目中没有：

```text
input/
output/
```

也没有关系。

运行程序后会自动创建。

---

### input 文件夹

`input/` 用于保存参考图片。

例如：

```text
input/
├── 001.jpg
├── 002.jpg
└── 003.png
```

程序会自动读取这里面的图片。

支持：

```text
.jpg
.jpeg
.png
.webp
.bmp
.tiff
.gif
```

---

### output 文件夹

`output/` 用于保存 AI 生成的图片。

例如：

```text
output/
├── 西红柿鸡蛋盖浇饭.jpg
├── 土豆牛肉盖浇饭.jpg
└── 土豆丝肉片盖浇饭.jpg
```

---

## 七、为什么 input 和 output 不提交到 Git？

项目的：

```text
input/
output/
```

通常会包含大量图片。

这些图片：

- 文件较大
- 属于用户自己的业务数据
- 不应该进入 Git 仓库
- 可能包含商业素材

因此建议加入 `.gitignore`。

Git 仓库只保存：

```text
代码
配置模板
依赖文件
README
```

而不保存：

```text
input/*.jpg
output/*.jpg
```

---

## 八、.env 不提交 Git

`.env` 中包含：

```text
DASHSCOPE_API_KEY
```

属于敏感信息。

因此：

```text
.env
```

必须加入 `.gitignore`。

不要把真实 API Key 提交到 GitHub。

建议可以提供：

```text
.env.example
```

例如：

```env
DASHSCOPE_API_KEY=sk-your-api-key-here
```

让其他人复制：

```bash
cp .env.example .env
```

然后填写自己的 API Key。

---

# 九、运行方式

## 方式一：命令行单张生成

运行：

```bash
python run.py
```

输入参考图片：

```text
001.jpg
```

输入菜品：

```text
西红柿鸡蛋盖浇饭
```

生成：

```text
output/西红柿鸡蛋盖浇饭.jpg
```

---

## 方式二：命令行批量生成

运行：

```bash
python app.py
```

输入：

```text
001.jpg
```

然后输入：

```text
西红柿鸡蛋盖浇饭，土豆牛肉盖浇饭，土豆丝肉片盖浇饭
```

程序会依次生成图片。

---

## 方式三：浏览器运行

运行：

```bash
python main.py
```

然后打开：

```text
http://127.0.0.1:7860
```

浏览器界面中：

### 第一步

选择参考图片：

```text
001.jpg
```

### 第二步

输入多个菜品：

```text
西红柿鸡蛋盖浇饭，土豆牛肉盖浇饭，土豆丝肉片盖浇饭
```

### 第三步

点击：

```text
开始批量生成
```

程序会逐个调用 Qwen Image 2.0 Pro。

---

# 十、批量生成逻辑

批量生成时：

```text
参考图片
    │
    ├── 菜品 A
    │
    ├── 菜品 B
    │
    ├── 菜品 C
    │
    └── 菜品 D
```

所有菜品使用同一张参考图片。

例如：

```text
input/001.jpg
```

生成：

```text
output/
├── 西红柿鸡蛋盖浇饭.jpg
├── 土豆牛肉盖浇饭.jpg
├── 土豆丝肉片盖浇饭.jpg
└── 青椒肉丝盖浇饭.jpg
```

---

# 十一、文件命名规则

输出文件名称直接使用输入的菜品名称。

例如输入：

```text
宫保鸡丁盖饭
```

输出：

```text
宫保鸡丁盖饭.jpg
```

如果输入：

```text
鱼香肉丝盖饭
```

输出：

```text
鱼香肉丝盖饭.jpg
```

---

# 十二、重复生成处理

如果输出文件已经存在：

```text
output/宫保鸡丁盖饭.jpg
```

程序会自动跳过：

```text
⏭ 宫保鸡丁盖浇饭：已存在，跳过
```

不会重复消耗 API 调用。

这也意味着可以进行断点续跑。

例如：

第一次生成：

```text
100 道菜
```

生成到第 60 道时程序停止。

第二次重新提交同样的 100 道菜：

```text
前 60 道 → 自动跳过
后 40 道 → 继续生成
```

---

# 十三、API 限制

本项目使用：

```text
qwen-image-2.0-pro-2026-06-22
```

调用阿里云百炼 API。

模型生成图片需要一定时间。

因此批量生成时采用：

```text
菜品 1
 ↓
等待 API 返回
 ↓
菜品 2
 ↓
等待 API 返回
 ↓
菜品 3
 ↓
等待 API 返回
```

而不是同时提交大量请求。

这样可以降低触发 API 限流的风险。

---

# 十四、故障处理

如果某个菜品生成失败：

```text
❌ 土豆牛肉盖浇饭：生成失败
```

程序不会停止整个批量任务。

而是继续：

```text
土豆牛肉盖浇饭 → 失败
                     ↓
土豆丝肉片盖浇饭 → 继续生成
                     ↓
青椒肉丝盖饭 → 继续生成
```

---

# 十五、推荐的 Git 工作方式

项目初始化：

```bash
git init
```

添加文件：

```bash
git add .
```

查看：

```bash
git status
```

提交：

```bash
git commit -m "Initial commit"
```

---

# 十六、安全注意事项

不要将以下内容提交到 Git：

```text
.env
input/
output/
.venv/
```

尤其不要提交：

```text
DASHSCOPE_API_KEY
```

如果 API Key 不慎提交到 GitHub，应立即在阿里云百炼控制台禁用/删除该 Key，并重新生成新的 API Key。

---

# 十七、项目文件说明

| 文件作用               |                |
| ------------------ | -------------- |
| `run.py`           | 命令行单张生成        |
| `app.py`           | 命令行批量生成        |
| `main.py`          | Gradio 浏览器批量生成 |
| `.env`             | API Key 配置     |
| `.env.example`     | API Key 配置模板   |
| `requirements.txt` | Python 依赖      |
| `input/`           | 参考图片           |
| `output/`          | AI 生成图片        |
| `.gitignore`       | Git 忽略规则       |
| `README.md`        | 项目说明           |

---

# 十八、快速开始

最简单的使用流程：

```bash
# 1. 创建虚拟环境
uv venv

# 2. 激活环境
source .venv/bin/activate

# 3. 安装依赖
uv pip install -r requirements.txt

# 4. 配置 API Key
cp .env.example .env

# 5. 将参考图片放入 input/
# 例如：
# input/001.jpg

# 6. 浏览器运行
python main.py
```

然后访问：

```text
http://127.0.0.1:7860
```

选择：

```text
001.jpg
```

输入：

```text
西红柿鸡蛋盖浇饭，土豆牛肉盖浇饭，土豆丝肉片盖浇饭
```

点击：

```text
开始批量生成
```

即可。

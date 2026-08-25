import os
import base64
import mimetypes
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv
import dashscope
from dashscope import MultiModalConversation

import gradio as gr


# ============================================================
# 加载 .env
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


# ============================================================
# 配置
# ============================================================

MODEL_NAME = "qwen-image-2.0-pro-2026-06-22"

dashscope.base_http_api_url = (
    "https://llm-0nr9mznstg4wrz4h.cn-beijing.maas.aliyuncs.com/api/v1"
)

API_KEY = os.getenv("DASHSCOPE_API_KEY")

INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".tiff",
    ".gif",
}


# ============================================================
# 生成参数
# ============================================================

# 单次 API 调用最大允许时间
API_TIMEOUT = 180

# API 失败后的最大重试次数
MAX_RETRIES = 2

# 两次重试之间等待时间
RETRY_DELAY = 5

# 图片下载超时时间
DOWNLOAD_TIMEOUT = 120


# ============================================================
# 创建目录
# ============================================================

INPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# 获取图片
# ============================================================

def get_image_files():

    files = []

    for file in INPUT_DIR.iterdir():

        if not file.is_file():
            continue

        if file.suffix.lower() in IMAGE_EXTENSIONS:
            files.append(file)

    return sorted(files)


def get_image_names():

    return [
        file.name
        for file in get_image_files()
    ]


# ============================================================
# 图片 Base64
# ============================================================

def encode_image(
    image_path: Path
):

    mime_type, _ = mimetypes.guess_type(
        str(image_path)
    )

    if (
        not mime_type
        or not mime_type.startswith("image/")
    ):

        raise ValueError(
            f"无法识别图片格式："
            f"{image_path.name}"
        )

    with open(
        image_path,
        "rb"
    ) as f:

        image_data = base64.b64encode(
            f.read()
        ).decode("utf-8")

    return (
        f"data:{mime_type};"
        f"base64,{image_data}"
    )


# ============================================================
# 菜品名称解析
# ============================================================

def parse_dish_names(
    text: str
):

    if not text:
        return []

    names = re.split(
        r"[,，、;；\n\r]+",
        text
    )

    names = [
        name.strip()
        for name in names
        if name.strip()
    ]

    # 去重
    unique_names = []

    for name in names:

        if name not in unique_names:

            unique_names.append(
                name
            )

    return unique_names


# ============================================================
# API 调用
# ============================================================

def call_qwen_image(
    dish_name: str,
    image_data: str
):
    """
    调用 Qwen Image 2.0 Pro。

    注意：
    该模型目前使用同步接口，因此这里使用线程
    + timeout 来避免 API 长时间阻塞整个 Gradio。
    """

    final_prompt = (
        f"请根据参考图片生成一张高质量的菜品图片。"
        f"参考图片主要用于参考整体构图、拍摄角度、"
        f"画面风格、光影、餐具摆放以及视觉表现方式。"
        f"请将参考图片中的主体菜品替换为：{dish_name}。"
        f"最终图片应该清晰、真实、自然，"
        f"具有专业餐饮摄影和商业美食摄影的效果。"
        f"重点突出菜品本身，"
        f"食物色泽自然，纹理真实，摆盘精致。"
    )

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "image": image_data
                },
                {
                    "text": final_prompt
                }
            ]
        }
    ]

    last_error = None

    # --------------------------------------------------------
    # 自动重试
    # --------------------------------------------------------

    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):

        start_time = time.time()

        try:

            print()
            print(
                f"[{dish_name}] "
                f"开始调用 API "
                f"(第 {attempt}/{MAX_RETRIES} 次)"
            )

            # ------------------------------------------------
            # 使用 DashScope SDK
            # ------------------------------------------------

            response = MultiModalConversation.call(

                api_key=API_KEY,

                model=MODEL_NAME,

                messages=messages,

                stream=False,

                n=1,

                watermark=False,

                prompt_extend=True,

                negative_prompt=(
                    "低质量、模糊、噪点、"
                    "畸形、变形、错误比例、"
                    "重复物体、杂乱背景、"
                    "不自然的光影、低清晰度、"
                    "过度曝光、过度锐化"
                ),

                size="1024*1024",
            )

            elapsed = time.time() - start_time

            print(
                f"[{dish_name}] "
                f"API 返回，耗时 "
                f"{elapsed:.1f} 秒"
            )

            # ------------------------------------------------
            # HTTP 状态
            # ------------------------------------------------

            if response.status_code != 200:

                last_error = (
                    f"HTTP {response.status_code} | "
                    f"{response.code} | "
                    f"{response.message}"
                )

                print(
                    f"[{dish_name}] "
                    f"API 错误：{last_error}"
                )

                if attempt < MAX_RETRIES:

                    print(
                        f"[{dish_name}] "
                        f"{RETRY_DELAY} 秒后重试..."
                    )

                    time.sleep(
                        RETRY_DELAY
                    )

                    continue

                return None, last_error

            # ------------------------------------------------
            # 获取结果
            # ------------------------------------------------

            choices = response.output.choices

            if not choices:

                raise RuntimeError(
                    "API 没有返回 choices"
                )

            content = (
                choices[0]
                .message
                .content
            )

            image_url = None

            for item in content:

                if isinstance(
                    item,
                    dict
                ):

                    if "image" in item:

                        image_url = (
                            item["image"]
                        )

                        break

            if not image_url:

                raise RuntimeError(
                    "API 返回结果中"
                    "没有找到图片 URL"
                )

            print(
                f"[{dish_name}] "
                f"生成成功"
            )

            return image_url, None

        except Exception as e:

            elapsed = time.time() - start_time

            last_error = str(e)

            print()
            print(
                f"[{dish_name}] "
                f"调用异常："
                f"{last_error}"
            )

            print(
                f"[{dish_name}] "
                f"已等待："
                f"{elapsed:.1f} 秒"
            )

            if attempt < MAX_RETRIES:

                print(
                    f"[{dish_name}] "
                    f"{RETRY_DELAY} 秒后重试..."
                )

                time.sleep(
                    RETRY_DELAY
                )

            else:

                return None, (
                    f"API 调用失败："
                    f"{last_error}"
                )

    return None, last_error


# ============================================================
# 下载图片
# ============================================================

def download_image(
    image_url: str,
    output_path: Path
):

    try:

        print(
            f"正在下载："
            f"{output_path.name}"
        )

        response = requests.get(
            image_url,
            stream=True,
            timeout=DOWNLOAD_TIMEOUT
        )

        response.raise_for_status()

        with open(
            output_path,
            "wb"
        ) as f:

            for chunk in response.iter_content(
                chunk_size=8192
            ):

                if chunk:

                    f.write(chunk)

        return True, None

    except Exception as e:

        return False, str(e)


# ============================================================
# 刷新图片
# ============================================================

def refresh_images():

    names = get_image_names()

    if not names:

        return gr.update(
            choices=[],
            value=None
        )

    return gr.update(
        choices=names,
        value=names[0]
    )


# ============================================================
# 批量生成
# ============================================================

def batch_generate(
    reference_image_name,
    dish_text,
    progress=gr.Progress()
):

    # ========================================================
    # 基础检查
    # ========================================================

    if not API_KEY:

        yield (
            "❌ 没有配置 `DASHSCOPE_API_KEY`",
            [],
            ""
        )

        return

    if not reference_image_name:

        yield (
            "❌ 请先选择参考图片。",
            [],
            ""
        )

        return

    if (
        not dish_text
        or not dish_text.strip()
    ):

        yield (
            "❌ 请输入菜品名称。",
            [],
            ""
        )

        return

    # ========================================================
    # 参考图片
    # ========================================================

    reference_image = (
        INPUT_DIR /
        Path(
            reference_image_name
        ).name
    )

    if not reference_image.exists():

        yield (
            f"❌ 找不到参考图片："
            f"{reference_image_name}",
            [],
            ""
        )

        return

    # ========================================================
    # 菜品
    # ========================================================

    dish_names = parse_dish_names(
        dish_text
    )

    if not dish_names:

        yield (
            "❌ 没有解析出有效的菜品名称。",
            [],
            ""
        )

        return

    # ========================================================
    # Base64
    # ========================================================

    try:

        print()
        print(
            "正在读取参考图片..."
        )

        image_data = encode_image(
            reference_image
        )

    except Exception as e:

        yield (
            f"❌ 读取参考图片失败："
            f"{str(e)}",
            [],
            ""
        )

        return

    # ========================================================
    # 初始化
    # ========================================================

    total = len(
        dish_names
    )

    results = []

    success_count = 0
    failed_count = 0
    skipped_count = 0

    status_lines = []

    # ========================================================
    # 批量生成
    # ========================================================

    for index, dish_name in enumerate(
        dish_names,
        start=1
    ):

        start_time = time.time()

        progress(
            (index - 1) / total,
            desc=(
                f"正在生成 "
                f"{index}/{total}："
                f"{dish_name}"
            )
        )

        output_path = (
            OUTPUT_DIR /
            f"{dish_name}.jpg"
        )

        # ----------------------------------------------------
        # 已存在
        # ----------------------------------------------------

        if output_path.exists():

            skipped_count += 1

            status_lines.append(
                f"⏭ {dish_name}：已存在，跳过"
            )

            results.append(
                str(output_path)
            )

            yield (
                "\n".join(
                    status_lines
                ),
                results,
                (
                    f"已完成 "
                    f"{index}/{total}"
                )
            )

            continue

        # ----------------------------------------------------
        # 调用 API
        # ----------------------------------------------------

        image_url, error = call_qwen_image(
            dish_name=dish_name,
            image_data=image_data
        )

        # ----------------------------------------------------
        # API 失败
        # ----------------------------------------------------

        if error:

            failed_count += 1

            elapsed = (
                time.time()
                - start_time
            )

            status_lines.append(
                f"❌ {dish_name}："
                f"生成失败 "
                f"({elapsed:.1f}s)"
            )

            yield (
                "\n".join(
                    status_lines
                ),
                results,
                (
                    f"已完成 "
                    f"{index}/{total}"
                )
            )

            continue

        # ----------------------------------------------------
        # 下载
        # ----------------------------------------------------

        success, error = download_image(
            image_url=image_url,
            output_path=output_path
        )

        if not success:

            failed_count += 1

            status_lines.append(
                f"❌ {dish_name}："
                f"下载失败："
                f"{error}"
            )

            yield (
                "\n".join(
                    status_lines
                ),
                results,
                (
                    f"已完成 "
                    f"{index}/{total}"
                )
            )

            continue

        # ----------------------------------------------------
        # 成功
        # ----------------------------------------------------

        success_count += 1

        elapsed = (
            time.time()
            - start_time
        )

        status_lines.append(
            f"✅ {dish_name}："
            f"生成成功 "
            f"({elapsed:.1f}s)"
        )

        results.append(
            str(output_path)
        )

        # ----------------------------------------------------
        # 更新页面
        # ----------------------------------------------------

        yield (
            "\n".join(
                status_lines
            ),
            results,
            (
                f"已完成 "
                f"{index}/{total}"
            )
        )

    # ========================================================
    # 完成
    # ========================================================

    final_status = (
        "### 🎉 批量生成完成\n\n"
        f"- 总数量：{total}\n"
        f"- ✅ 成功：{success_count}\n"
        f"- ⏭ 跳过：{skipped_count}\n"
        f"- ❌ 失败：{failed_count}\n\n"
        f"图片保存目录："
        f"`{OUTPUT_DIR}`"
    )

    progress(
        1.0,
        desc="全部完成"
    )

    yield (
        final_status,
        results,
        "全部完成"
    )


# ============================================================
# Gradio UI
# ============================================================

with gr.Blocks(
    title="Qwen Image 2.0 Pro 菜品图片生成"
) as demo:

    gr.Markdown(
        """
# 🍚 Qwen Image 2.0 Pro 菜品图片生成

使用一张参考图片，批量生成不同菜品的餐饮图片。

**参考图片只需要选择一次，所有菜品都会使用同一张参考图片。**
"""
    )

    # ========================================================
    # 参考图片
    # ========================================================

    with gr.Row():

        reference_image = gr.Dropdown(
            label="参考图片",
            choices=get_image_names(),
            value=(
                get_image_names()[0]
                if get_image_names()
                else None
            ),
            interactive=True
        )

        refresh_button = gr.Button(
            "🔄 刷新图片",
            scale=0
        )

    refresh_button.click(
        fn=refresh_images,
        inputs=[],
        outputs=reference_image
    )

    # ========================================================
    # 菜品名称
    # ========================================================

    dish_text = gr.Textbox(
        label="菜品名称",
        placeholder=(
            "请输入一个或多个菜品名称，例如：\n\n"
            "西红柿鸡蛋盖浇饭，"
            "土豆牛肉盖浇饭，"
            "土豆丝肉片盖浇饭"
        ),
        lines=6
    )

    gr.Markdown(
        """
支持：

- 中文逗号 `，`
- 英文逗号 `,`
- 中文顿号 `、`
- 中文分号 `；`
- 英文分号 `;`
- 换行
"""
    )

    # ========================================================
    # 开始按钮
    # ========================================================

    generate_button = gr.Button(
        "🚀 开始批量生成",
        variant="primary",
        size="lg"
    )

    # ========================================================
    # 状态
    # ========================================================

    status = gr.Markdown(
        value="等待开始..."
    )

    progress_text = gr.Textbox(
        label="生成进度",
        value="等待开始...",
        interactive=False
    )

    # ========================================================
    # Gallery
    # ========================================================

    result_gallery = gr.Gallery(
        label="生成结果",
        columns=3,
        rows=None,
        height="auto",
        object_fit="contain"
    )

    # ========================================================
    # 绑定
    # ========================================================

    generate_button.click(
        fn=batch_generate,
        inputs=[
            reference_image,
            dish_text
        ],
        outputs=[
            status,
            result_gallery,
            progress_text
        ]
    )


# ============================================================
# 启动
# ============================================================

if __name__ == "__main__":

    print()
    print("=" * 60)
    print(
        "Qwen Image 2.0 Pro "
        "菜品图片生成工具"
    )
    print("=" * 60)
    print()

    print(
        f"项目目录：{BASE_DIR}"
    )

    print(
        f"参考图片目录：{INPUT_DIR}"
    )

    print(
        f"输出目录：{OUTPUT_DIR}"
    )

    print()

    if not API_KEY:

        print(
            "⚠️ 警告："
            "没有找到 DASHSCOPE_API_KEY"
        )

        print(
            "请检查 .env 文件。"
        )

    else:

        print(
            "✅ DASHSCOPE_API_KEY 已加载"
        )

    print()

    print(
        f"单次 API 最大重试："
        f"{MAX_RETRIES} 次"
    )

    print(
        f"下载超时："
        f"{DOWNLOAD_TIMEOUT} 秒"
    )

    print()

    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True
    )

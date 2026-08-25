import os
import sys
import base64
import mimetypes
import re
from pathlib import Path

import requests
from dotenv import load_dotenv
import dashscope
from dashscope import MultiModalConversation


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

# 阿里百炼 API 地址
dashscope.base_http_api_url = (
    "https://llm-0nr9mznstg4wrz4h.cn-beijing.maas.aliyuncs.com/api/v1"
)

# API Key
API_KEY = os.getenv("DASHSCOPE_API_KEY")

# 输入、输出目录
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"

# 支持的图片格式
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
# 检查 API Key
# ============================================================

def check_api_key():
    """检查 DASHSCOPE_API_KEY 是否存在。"""

    if not API_KEY:
        print()
        print("❌ 错误：没有找到 DASHSCOPE_API_KEY")
        print()
        print(f"请检查 .env 文件：{ENV_FILE}")
        print()
        print("正确格式应该是：")
        print()
        print("DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx")
        print()

        sys.exit(1)


# ============================================================
# 创建目录
# ============================================================

def create_directories():
    """创建 input 和 output 目录。"""

    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 获取 input 文件夹中的图片
# ============================================================

def get_image_files():
    """获取 input 文件夹中的所有图片。"""

    files = []

    for file in INPUT_DIR.iterdir():

        if not file.is_file():
            continue

        if file.suffix.lower() in IMAGE_EXTENSIONS:
            files.append(file)

    return sorted(files)


# ============================================================
# Base64 编码图片
# ============================================================

def encode_image(image_path: Path) -> str:
    """
    将本地图片转换成 Base64 Data URL。
    """

    mime_type, _ = mimetypes.guess_type(str(image_path))

    if not mime_type or not mime_type.startswith("image/"):
        raise ValueError(
            f"无法识别图片格式：{image_path.name}"
        )

    with open(image_path, "rb") as f:
        image_data = base64.b64encode(
            f.read()
        ).decode("utf-8")

    return f"data:{mime_type};base64,{image_data}"


# ============================================================
# 选择参考图片
# ============================================================

def select_reference_image():
    """
    让用户输入 input 文件夹中的参考图片名称。
    """

    image_files = get_image_files()

    print()
    print("当前 input 文件夹中的参考图片：")
    print()

    if image_files:

        for file in image_files:
            print(f"  {file.name}")

    else:

        print("  （暂无图片）")

    print()

    while True:

        image_name = input(
            "请输入参考图片名称，例如 001.jpg："
        ).strip()

        if not image_name:
            print("❌ 图片名称不能为空。")
            continue

        # 防止用户输入 ../../xxx
        image_name = Path(image_name).name

        image_path = INPUT_DIR / image_name

        if not image_path.exists():

            print()
            print(
                f"❌ 找不到图片：{image_name}"
            )
            print()

            continue

        if not image_path.is_file():

            print(
                f"❌ 不是一个文件：{image_name}"
            )

            continue

        if image_path.suffix.lower() not in IMAGE_EXTENSIONS:

            print(
                f"❌ 不支持的图片格式："
                f"{image_path.suffix}"
            )

            continue

        return image_path


# ============================================================
# 解析菜品名称
# ============================================================

def parse_dish_names(text: str):
    """
    将用户输入的菜品名称拆分成列表。

    支持：
        中文逗号：，
        英文逗号：,
        中文顿号：、
        分号：；
        英文分号：;
        换行

    例如：

        西红柿鸡蛋盖浇饭，土豆牛肉盖浇饭，土豆丝肉片盖浇饭

    返回：

        [
            "西红柿鸡蛋盖浇饭",
            "土豆牛肉盖浇饭",
            "土豆丝肉片盖浇饭"
        ]
    """

    # 支持中文/英文逗号、顿号、中英文分号、换行
    names = re.split(
        r"[,，、;；\n\r]+",
        text
    )

    # 去除首尾空格
    names = [
        name.strip()
        for name in names
        if name.strip()
    ]

    # 去重，同时保持原来的顺序
    unique_names = []

    for name in names:

        if name not in unique_names:
            unique_names.append(name)

    return unique_names


# ============================================================
# 输入菜品名称
# ============================================================

def input_dish_names():
    """
    获取用户输入的菜品名称。

    支持一次输入多个菜品。
    """

    while True:

        print()
        print("请输入要生成的菜品名称。")
        print()
        print("多个菜品可以使用中文或英文逗号分隔，例如：")
        print()
        print(
            "西红柿鸡蛋盖浇饭，土豆牛肉盖浇饭，"
            "土豆丝肉片盖浇饭"
        )
        print()

        text = input(
            "菜品名称："
        ).strip()

        if not text:
            print()
            print("❌ 菜品名称不能为空。")
            continue

        dish_names = parse_dish_names(text)

        if not dish_names:
            print()
            print("❌ 没有解析出有效的菜品名称。")
            continue

        return dish_names


# ============================================================
# 生成单个菜品
# ============================================================

def generate_image(
    reference_image: Path,
    dish_name: str,
    image_data: str
):
    """
    使用同一张参考图片生成一个菜品图片。

    image_data 已经提前 Base64 编码，
    批量生成时无需重复读取参考图片。
    """

    print()
    print("-" * 60)
    print(f"正在生成：{dish_name}")
    print("-" * 60)

    # --------------------------------------------------------
    # Prompt
    # --------------------------------------------------------

    final_prompt = (
        f"请根据参考图片生成一张高质量的菜品图片。"
        f"参考图片主要用于参考整体构图、拍摄角度、"
        f"画面风格、光影、餐具摆放以及视觉表现方式。"
        f"请将参考图片中的主体菜品替换为：{dish_name}。"
        f"最终图片应该清晰、真实、自然，"
        f"具有专业餐饮摄影和商业美食摄影的效果。"
        f"重点突出菜品本身，食物色泽自然，"
        f"纹理真实，摆盘精致。"
    )

    # --------------------------------------------------------
    # Messages
    # --------------------------------------------------------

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

    try:

        response = MultiModalConversation.call(

            api_key=API_KEY,

            model=MODEL_NAME,

            messages=messages,

            # 同步调用
            stream=False,

            # 每次只生成 1 张
            n=1,

            # 不添加水印
            watermark=False,

            # 自动优化 Prompt
            prompt_extend=True,

            # 反向提示词
            negative_prompt=(
                "低质量、模糊、噪点、"
                "畸形、变形、错误比例、"
                "重复物体、杂乱背景、"
                "不自然的光影、低清晰度、"
                "过度曝光、过度锐化"
            ),

            # 输出尺寸
            size="1024*1024",
        )

    except Exception as e:

        print()
        print(f"❌ {dish_name}：API 调用失败")
        print(f"错误：{str(e)}")

        return None

    # --------------------------------------------------------
    # HTTP 状态检查
    # --------------------------------------------------------

    if response.status_code != 200:

        print()
        print(f"❌ {dish_name}：图片生成失败")

        print(
            f"HTTP 状态码：{response.status_code}"
        )

        print(
            f"错误代码：{response.code}"
        )

        print(
            f"错误信息：{response.message}"
        )

        return None

    # --------------------------------------------------------
    # 获取图片 URL
    # --------------------------------------------------------

    try:

        choices = response.output.choices

        if not choices:
            raise RuntimeError(
                "API 没有返回 choices"
            )

        content = choices[0].message.content

        image_url = None

        for item in content:

            if isinstance(item, dict):

                if "image" in item:

                    image_url = item["image"]

                    break

        if not image_url:
            raise RuntimeError(
                "API 返回结果中没有找到图片 URL"
            )

    except Exception as e:

        print()
        print(f"❌ {dish_name}：解析 API 返回结果失败")
        print(f"错误：{str(e)}")

        return None

    return image_url


# ============================================================
# 下载图片
# ============================================================

def download_image(
    image_url: str,
    output_path: Path
):
    """
    下载生成后的图片。
    """

    try:

        response = requests.get(
            image_url,
            stream=True,
            timeout=300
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

        return True

    except Exception as e:

        print()
        print(
            f"❌ 下载图片失败："
            f"{output_path.name}"
        )

        print(
            f"错误：{str(e)}"
        )

        return False


# ============================================================
# 批量生成
# ============================================================

def batch_generate(
    reference_image: Path,
    dish_names
):
    """
    批量生成菜品图片。

    所有菜品使用同一张参考图片。
    """

    print()
    print("=" * 60)
    print("批量生成任务")
    print("=" * 60)

    print()
    print(f"参考图片：{reference_image.name}")
    print(f"生成数量：{len(dish_names)}")
    print()

    for index, dish_name in enumerate(
        dish_names,
        start=1
    ):

        print(
            f"{index}. {dish_name}"
        )

    print()

    # --------------------------------------------------------
    # 提前 Base64 编码参考图片
    #
    # 因为所有菜品都使用同一张图片，
    # 所以只需要编码一次。
    # --------------------------------------------------------

    print("正在准备参考图片...")

    try:

        image_data = encode_image(
            reference_image
        )

    except Exception as e:

        print()
        print("❌ 读取参考图片失败")
        print(str(e))
        sys.exit(1)

    # --------------------------------------------------------
    # 统计
    # --------------------------------------------------------

    success_list = []
    failed_list = []
    skipped_list = []

    # --------------------------------------------------------
    # 开始批量生成
    # --------------------------------------------------------

    for index, dish_name in enumerate(
        dish_names,
        start=1
    ):

        print()
        print()
        print(
            f"【{index}/{len(dish_names)}】"
            f" {dish_name}"
        )

        output_path = (
            OUTPUT_DIR /
            f"{dish_name}.jpg"
        )

        # ----------------------------------------------------
        # 已存在文件
        # ----------------------------------------------------

        if output_path.exists():

            print()
            print(
                f"⚠️ 文件已经存在："
                f"{output_path.name}"
            )

            confirm = input(
                "是否重新生成并覆盖？"
                "输入 y 覆盖，其他键跳过："
            ).strip().lower()

            if confirm != "y":

                print(
                    f"⏭ 已跳过：{dish_name}"
                )

                skipped_list.append(
                    dish_name
                )

                continue

        # ----------------------------------------------------
        # 调用模型
        # ----------------------------------------------------

        image_url = generate_image(
            reference_image=reference_image,
            dish_name=dish_name,
            image_data=image_data
        )

        if not image_url:

            failed_list.append(
                dish_name
            )

            continue

        # ----------------------------------------------------
        # 下载图片
        # ----------------------------------------------------

        print()
        print("正在下载生成结果...")

        success = download_image(
            image_url=image_url,
            output_path=output_path
        )

        if success:

            print()
            print(
                f"✅ 生成成功："
                f"{output_path.name}"
            )

            success_list.append(
                dish_name
            )

        else:

            failed_list.append(
                dish_name
            )

    # ========================================================
    # 批量任务结束
    # ========================================================

    print()
    print()
    print("=" * 60)
    print("批量生成完成")
    print("=" * 60)

    print()

    print(
        f"总任务数：{len(dish_names)}"
    )

    print(
        f"成功：{len(success_list)}"
    )

    print(
        f"失败：{len(failed_list)}"
    )

    print(
        f"跳过：{len(skipped_list)}"
    )

    # --------------------------------------------------------
    # 成功
    # --------------------------------------------------------

    if success_list:

        print()
        print("✅ 成功生成：")

        for dish_name in success_list:

            print(
                f"  - {dish_name}.jpg"
            )

    # --------------------------------------------------------
    # 失败
    # --------------------------------------------------------

    if failed_list:

        print()
        print("❌ 生成失败：")

        for dish_name in failed_list:

            print(
                f"  - {dish_name}"
            )

    # --------------------------------------------------------
    # 跳过
    # --------------------------------------------------------

    if skipped_list:

        print()
        print("⏭ 已跳过：")

        for dish_name in skipped_list:

            print(
                f"  - {dish_name}"
            )

    print()
    print(
        f"图片保存目录：{OUTPUT_DIR}"
    )

    print()


# ============================================================
# 主程序
# ============================================================

def main():

    print()
    print("=" * 60)
    print("Qwen Image 2.0 Pro 菜品图片生成工具")
    print("=" * 60)

    # --------------------------------------------------------
    # 初始化
    # --------------------------------------------------------

    check_api_key()

    create_directories()

    # --------------------------------------------------------
    # 显示目录
    # --------------------------------------------------------

    print()
    print(f"项目目录：{BASE_DIR}")
    print(f"参考图片：{INPUT_DIR}")
    print(f"生成图片：{OUTPUT_DIR}")

    # --------------------------------------------------------
    # 选择参考图片
    # --------------------------------------------------------

    reference_image = select_reference_image()

    # --------------------------------------------------------
    # 输入菜品名称
    # --------------------------------------------------------

    dish_names = input_dish_names()

    # --------------------------------------------------------
    # 显示确认
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("即将生成以下图片")
    print("=" * 60)

    print()

    for index, dish_name in enumerate(
        dish_names,
        start=1
    ):

        print(
            f"{index}. {dish_name}"
        )

    print()
    print(
        f"共 {len(dish_names)} 个菜品"
    )

    print()
    print(
        f"统一参考图片："
        f"{reference_image.name}"
    )

    print()

    confirm = input(
        "确认开始批量生成？"
        "输入 y 开始，其他键取消："
    ).strip().lower()

    if confirm != "y":

        print()
        print("已取消。")
        print()

        return

    # --------------------------------------------------------
    # 批量生成
    # --------------------------------------------------------

    batch_generate(
        reference_image=reference_image,
        dish_names=dish_names
    )


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":
    main()

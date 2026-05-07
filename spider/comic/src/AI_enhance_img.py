import os
import subprocess
import sys
import time
import shutil
from pathlib import Path
import uuid

# ======================== 配置区 ========================
target_root = Path(__file__).parent.parent.parent.parent / "info_container_hd"
source_root = Path(__file__).parent.parent / "info_container"
TOOL_PATH = Path(__file__).parent.parent / r"realesrgan-ncnn-vulkan-20220424-windows\realesrgan-ncnn-vulkan.exe"
SCALE = 2
MODEL = "realesr-animevideov3"
OUTPUT_FORMAT = "jpg"
QUALITY = 85
TEMP_DIR = r"C:\temp_realesrgan"
# =========================================================


def log(name):
    from pathlib import Path
    file=Path(__file__).parent.parent/"info_container"/"config.txt"
    with open(file,'a',encoding="utf-8") as f:
        f.write(f"{name}\n")

def read_log():
    """读取需跳过的漫画名列表（config.txt）"""
    file = Path(__file__).parent.parent / "info_container" / "config.txt"
    with open(file, 'r', encoding="utf-8") as f:
        content = f.read()
    return [line.strip() for line in content.splitlines() if line.strip()]


def get_file_size_mb(path):
    if not path.exists():
        return 0.0
    return round(path.stat().st_size / (1024 * 1024), 2)


def ensure_target_dir():
    """增量创建目标目录：只复制源中存在但目标中不存在的子目录"""
    target_root.mkdir(parents=True, exist_ok=True)
    source_dirs = [d for d in source_root.iterdir() if d.is_dir()]
    new_dirs_copied = 0

    for src_dir in source_dirs:
        dst_dir = target_root / src_dir.name
        if not dst_dir.exists():
            print(f"[复制] 新增子目录: {src_dir.name}")
            shutil.copytree(src_dir, dst_dir)
            new_dirs_copied += 1

    print(f"[复制] 已复制 {new_dirs_copied} 个新子目录")


def process_image_with_temp(input_path, output_path):
    """
    对单张图片进行 realesrgan 超分辨率处理
    成功：将输出保存为同名的 .jpg，同时删除 info_container_hd 中的原始 .png
    失败：保留原始 .png，不进行任何删除
    返回 (是否成功, 原始大小MB, 处理后大小MB)
    """
    size_before = get_file_size_mb(input_path)
    print(f"[处理] {input_path.name} (原始大小: {size_before:.2f} MB)")

    tmp_dir = Path(TEMP_DIR)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_name = f"{uuid.uuid4()}.png"
    tmp_input = tmp_dir / tmp_name
    tmp_output = tmp_dir / f"{uuid.uuid4()}.{OUTPUT_FORMAT}"

    shutil.copy2(input_path, tmp_input)

    cmd = [
        TOOL_PATH,
        "-i", str(tmp_input),
        "-o", str(tmp_output),
        "-s", str(SCALE),
        "-n", MODEL,
        "-f", OUTPUT_FORMAT
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and tmp_output.exists() and tmp_output.stat().st_size > 0:
            final_output = output_path.with_suffix(f".{OUTPUT_FORMAT}")
            # 如果目标 .jpg 已存在（例如重新运行），先删除避免移动失败
            if final_output.exists():
                final_output.unlink()
            shutil.move(str(tmp_output), final_output)
            size_after = get_file_size_mb(final_output)
            ratio = size_after / size_before if size_before > 0 else 0
            print(f"  ✓ 成功 → {size_after:.2f} MB (膨胀 {ratio:.1f} 倍)")

            # ===== 核心改动：成功处理后立即删除 info_container_hd 中的原 .png =====
            try:
                input_path.unlink()
                # 如果该目录只含此 .png，删除后目录为空，可选择保留不影响
            except Exception as e:
                print(f"  ⚠ 删除原始 PNG 失败（{input_path}）: {e}")

            return True, size_before, size_after
        else:
            print(f"  ✗ 失败 (返回码: {result.returncode})")
            if result.stderr:
                print(f"    错误信息: {result.stderr[:200]}")
            return False, size_before, 0
    except subprocess.TimeoutExpired:
        print(f"  ✗ 超时（超过300秒）")
        return False, size_before, 0
    except Exception as e:
        print(f"  ✗ 异常: {e}")
        return False, size_before, 0
    finally:
        # 清理临时文件（无论成功失败）
        try:
            if tmp_input.exists():
                tmp_input.unlink()
            if tmp_output.exists():
                tmp_output.unlink()
        except:
            pass


def main():
    print('='*10+"开始AI图片变清晰"+'='*10)
    start_time = time.time()

    # 读取跳过规则
    skip_dirs = set(read_log())
    if skip_dirs:
        print(f"[跳过规则] 以下漫画目录将跳过处理：{', '.join(skip_dirs)}")
    else:
        print("[跳过规则] 无跳过目录，全部处理")

    # 增量准备目标目录
    ensure_target_dir()

    # 收集所有待处理的 PNG 文件（只处理 info_container_hd 下的）
    png_files = list(target_root.rglob("*.png"))
    print(f"\n找到 {len(png_files)} 个 PNG 文件（含已复制的新文件）\n")

    total_before = 0.0
    total_after = 0.0
    success_count = 0
    fail_count = 0
    skip_count = 0

    for idx, img_path in enumerate(png_files, 1):
        # 检查该图片的直接父目录名是否在跳过列表中
        parent_dir_name = img_path.parent.name
        if parent_dir_name in skip_dirs:
            print(f"\n[{idx}/{len(png_files)}] {img_path.name} (父目录 '{parent_dir_name}' 在跳过列表中) → 跳过")
            skip_count += 1
            continue

        print(f"\n[{idx}/{len(png_files)}] ", end="")
        ok, before, after = process_image_with_temp(img_path, img_path)
        if ok:
            success_count += 1
            total_before += before
            total_after += after
            log(parent_dir_name)
        else:
            fail_count += 1

    elapsed = time.time() - start_time
    print("\n" + "=" * 50)
    print(f"处理完成！")
    print(f"成功: {success_count} 张，失败: {fail_count} 张，跳过: {skip_count} 张")
    print(f"原始总大小: {total_before:.2f} MB")
    print(f"处理后总大小: {total_after:.2f} MB")
    if total_before > 0:
        print(f"总膨胀倍率: {total_after / total_before:.1f} 倍")
    print(f"总耗时: {elapsed:.1f} 秒")
    print(f"高清图片位置: {target_root.resolve()}")

    # 不再需要全局 delete 步骤
    print("所有原始 PNG 已在处理成功后自动清理。")

def call():
    main()


def process_single_comic(name):
    """
    根据漫画名自动拼接源、目标路径，完成超分辨率。
    目标目录 = 目标父目录 + 漫画名（不会重复）
    """
    # 源漫画目录（你原来的 info_container）
    src_path = fr"C:\Users\29488\Desktop\Python\myWeb为了解决项目太大撑爆远程仓库而创建的文件夹\爬虫爬取的原资源\info_container\{name}"
    # 目标父目录（不要再带漫画名！）
    dst_parent_dir = Path(fr"C:\Users\29488\Desktop\Python\myWeb为了解决项目太大撑爆远程仓库而创建的文件夹\AI增强后的图片\info_container_hd")

    src_dir = Path(src_path)
    comic_name = src_dir.name
    dst_dir = dst_parent_dir / comic_name          # 这里只会加一层

    print(f"\n{'='*10} 开始处理单个漫画: {comic_name} {'='*10}")
    print(f"源目录: {src_dir}")
    print(f"目标目录: {dst_dir}")

    if dst_dir.exists():
        print(f"[清理] 删除旧目录: {dst_dir}")
        shutil.rmtree(dst_dir)

    print(f"[复制] {src_dir} -> {dst_dir}")
    shutil.copytree(src_dir, dst_dir)

    png_files = list(dst_dir.rglob("*.png"))
    print(f"共找到 {len(png_files)} 个 PNG 文件待处理\n")

    total_before = 0.0
    total_after = 0.0
    success_count = 0
    fail_count = 0

    for idx, img_path in enumerate(png_files, 1):
        print(f"[{idx}/{len(png_files)}] ", end="")
        ok, before, after = process_image_with_temp(img_path, img_path)
        if ok:
            success_count += 1
            total_before += before
            total_after += after
        else:
            fail_count += 1

    print(f"\n{'='*30}")
    print(f"漫画 [{comic_name}] 处理完毕")
    print(f"成功: {success_count} 张，失败: {fail_count} 张")
    if success_count > 0:
        print(f"原始大小: {total_before:.2f} MB → 处理后: {total_after:.2f} MB")
    print(f"输出位置: {dst_dir.resolve()}")


if __name__ == "__main__":
    names = [
        "CLANNAD-after story",
        "命运-奇异赝品 黎明低语",
        "孤独摇滚！",
        "爱上她的理由",
        "航海王",
        "轻音少女",
        "轻音少女 第二季",
        "【我推的孩子】",
        "【我推的孩子】 第二季",
        "【我推的孩子】 第三季"
    ]
    for name in names:
        print(f"{name} ok")
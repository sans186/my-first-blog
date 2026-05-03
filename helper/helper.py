from pathlib import Path
import shutil

def rename_secondary(type_code):
    src_type="img" if type_code else "vid"
    dst_type="images" if type_code else "videos"
    ext="png" if type_code else "mp4"

    src_dir=Path(__file__).parent/f"to_be_secondary_{src_type}"
    dst_dir=Path(__file__).parent.parent/"static"/dst_type
    config=Path(__file__).parent/"config.json"

    import json
    with open(config,'r',encoding="utf-8") as f:
        data=json.load(f)
        num=data[f"{src_type}_num"]
    files=src_dir.iterdir()

    for file in files:
        num+=1
        new_name=f"secondary{num}.{ext}"
        dst=dst_dir/new_name
        shutil.move(str(file), str(dst))

    with open(config, 'w', encoding="utf-8") as f:
        to_write = {
            f"{src_type}_num": num
        }
        json.dump(to_write, f, ensure_ascii=False, indent=2)
    print(f"{src_type} 转化成功")
def select_main_file(type_code,x):
    dst_type="images" if type_code else "videos"
    ext="png" if type_code else "mp4"

    path1=Path(__file__).parent.parent/"static"/f"{dst_type}"/f"secondary{x}.{ext}"
    path2=Path(__file__).parent.parent/"static"/f"{dst_type}"/f"main.{ext}"


    parent = path1.parent
    temp_name = "._temp_swap"
    temp_path = parent / temp_name

    path1.rename(temp_path)
    path2.rename(path1)
    temp_path.rename(path2)

    print(f"主背景 {ext} {x} 选择成功")

def recycle_secondary(list):
    for x in list:
        src=Path(__file__).parent.parent/"static"/"images"/f"secondary{x}.png"
        dst=Path(__file__).parent.parent/"static"/"images"/f"recycle_secondary"/f"secondary{x}.png"
        import shutil
        shutil.move(str(src),str(dst))
        print(f"{x} 回收成功")

def add_secondary(list):
    for x in list:
        src=Path(__file__).parent.parent/"static"/"images"/f"recycle_secondary"/f"secondary{x}.png"
        dst=Path(__file__).parent.parent/"static"/"images"/f"secondary{x}.png"
        shutil.move(str(src),str(dst))
        print(f"{x} 加入成功")


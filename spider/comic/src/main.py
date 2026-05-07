import json

import requests
from bs4 import BeautifulSoup


def get_soup(url):
    headers={
        "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36 Edg/147.0.0.0"
    }
    response=requests.get(url,headers=headers)
    response.encoding="utf-8"
    if response.status_code==200:
        soup=BeautifulSoup(response.text,"html.parser")
        return soup
    else:
        print(response.status_code)
        return None
def download_img(url,name,file_name="cover"):
    from pathlib import Path
    import requests

    if url.startswith('//'):
        url = 'https:' + url

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36 Edg/147.0.0.0",
        "Referer": "https://bgm.tv/"
    }

    file=Path(__file__).parent.parent/"info_container"/f"{name}"/f"{file_name}.png"
    file.parent.mkdir(parents=True,exist_ok=True)
    try:
        resp=requests.get(url,headers=headers,timeout=15)
        with open(file,'wb') as f:
            f.write(resp.content)
            print(f"{name}: {file_name}图片下载成功")
    except Exception as e:
        print(f"图片下载失败 {e}")

def new_dir(name):
    from pathlib import Path
    dir=Path(__file__).parent.parent/"info_container"/f"{name}"
    dir.mkdir(exist_ok=True,parents=True)

def write_info(info):
    from pathlib import Path
    name=info.get("name")
    file=Path(__file__).parent.parent/"info_container"/f"{name}"/"info.json"
    with open(file,"w",encoding="utf-8") as f:
        json.dump(info,f,ensure_ascii=False,indent=2)
        print(f"{name} json写入成功")


def read_log():
    from pathlib import Path
    file = Path(__file__).parent.parent / "info_container" / "config.txt"

    file.parent.mkdir(parents=True, exist_ok=True)
    if not file.exists():
        with open(file, 'w', encoding="utf-8") as f:
            f.write("")  # 创建空文件
        return ""

    with open(file, 'r', encoding="utf-8") as f:
        return f.read()

def read_and_upload_count():
    from pathlib import Path
    file=Path(__file__).parent.parent/"info_container"/"count.json"
    with open(file,'r',encoding="utf-8") as f:
        data=json.load(f)
        res=data["num"]
        data["num"]=res+1
    with open(file,'w',encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)

    return res

def handle_inner(url):
    from pathvalidate import sanitize_filename
    inner_soup = get_soup(url)

    lis = inner_soup.find("ul", attrs={"id": "infobox"}).find_all("li")

    #处理基本信息，动画名，画数，放送时间
    name_text = lis[0].text
    if name_text.startswith("中文名: "):
        name=name_text.replace("中文名: ","")
        if name in read_log().split("\n"):
            print(f"动画 {name} 已被处理过,跳过")
            return
    else:
        name="暂无"


    num_text = lis[1].text
    if num_text.startswith("话数: "):
        num=num_text.replace("话数: ","")
    else:
        num="暂无"

    time_text=lis[2].text
    if time_text.startswith("放送开始: "):
        time=time_text.replace("放送开始: ","")
    else:
        time="暂无"

    new_dir(name)
    #处理简介
    description_content=inner_soup.find("div",attrs={"id":"subject_summary"}).text
    if "[简介原文]" in description_content:
        description=description_content.split("[简介原文]",2)[0].strip()
    else:
        description=description_content.strip()

    #下载封面
    cover_url=inner_soup.find("div",attrs={"id":"bangumiInfo"}).find("a").get("href")
    download_img(cover_url,name)

    #处理主角
    # 处理主角
    characters = []
    characters_soup = inner_soup.find("ul", attrs={"id": "browserItemList"}).find_all("li")
    for character_soup in characters_soup:
        info = character_soup.find("div", attrs={"class": "info"})
        if not info:
            continue

        jobs_elem = info.find("p", attrs={"class": "jobs"})
        if not jobs_elem:
            continue

        job_span = jobs_elem.find("span")
        if not job_span:
            continue

        character_job = job_span.text.strip()
        if character_job != "主角":
            break


        # 安全获取CV信息
        badge_actors = info.find_all("p", attrs={"class": "badge_actor"})
        cv_name=""
        if badge_actors:
            for badge_actor in badge_actors:
                cv_name += badge_actor.text.strip().replace("CV\n", "")+" "
        else:
            cv_name="暂无"

        name_link = character_soup.find("a")
        if not name_link:
            continue
        character_inner_url = "https://bgm.tv" + name_link.get("href")
        character_inner_soup=get_soup(character_inner_url)

        info=character_inner_soup.find("ul",attrs={"id":"infobox"}).find_all("li")
        name_text=info[0].text
        if name_text.startswith("简体中文名: "):
            character_name=name_text.replace("简体中文名: ","")
        else:
            character_name="暂无"
        from pathvalidate import sanitize_filename
        character_name = sanitize_filename(character_name)


        character = {
            "name": character_name,
            "cv_name": cv_name
        }
        characters.append(character)

        # 下载人物图片
        try:
            url=character_inner_soup.find("div", attrs={"id": "columnCrtA"}).find("a").get("href")
            if url:
                download_img(url, name, character_name)
            else:
                print(f"未找到图片url: {character_name}")
        except Exception as e:
            print(f"下载角色 {character_name} 图片时出错: {e}")

    #整合信息
    id=read_and_upload_count()
    info={
        "id":id,
        "name":name,
        "num":num,
        "time":time,
        "description":description,
        "characters":{}
    }
    for i in range(len(characters)):
        info.get("characters")[i+1]=characters[i]
    write_info(info)

def handle_index(url):
    soup=get_soup(url)
    ul=soup.find("ul",attrs={"id":"browserItemList"})
    lis=ul.find_all("li")
    inner_urls=[]
    for li in lis:
        if li is None:
            break
        inner_url=f"https://bgm.tv{li.find("a").get("href")}"
        inner_urls.append(inner_url)

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=10) as executor:
        executor.map(handle_inner,inner_urls)

def main():
    for x in range(2):
        url=f"https://bgm.tv/anime/list/1228759/collect?page={x}"
        handle_index(url)

    import AI_enhance_img
    AI_enhance_img.call()

if __name__=="__main__":
    urls=[
        "https://bgm.tv/subject/406472",
        "https://bgm.tv/subject/402128",
        "https://bgm.tv/subject/328609",
        "https://bgm.tv/subject/975",
        "https://bgm.tv/subject/1424",
        "https://bgm.tv/subject/3774",
        "https://bgm.tv/subject/386809",
        "https://bgm.tv/subject/443428"
    ]
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=10) as executor:
        executor.map(handle_inner, urls)
import json

import requests
from bs4 import BeautifulSoup
from charset_normalizer.cd import characters_popularity_compare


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
def download_img(url,name,type="cover"):
    from pathlib import Path
    import requests

    if url.startswith('//'):
        url = 'https:' + url

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36 Edg/147.0.0.0",
        "Referer": "https://bgm.tv/"
    }

    file=Path(__file__).parent.parent/"info_container"/f"{name}"/f"{type}.png"
    file.parent.mkdir(parents=True,exist_ok=True)
    try:
        resp=requests.get(url,headers=headers,timeout=15)
        with open(file,'wb') as f:
            f.write(resp.content)
            print(f"{name}: {type}图片下载成功")
    except Exception as e:
        print(f"图片下载失败 {e}")

def new_dir(name):
    from pathlib import Path
    dir=Path(__file__).parent.parent/"info_container"/f"{name}"
    dir.mkdir(exist_ok=True)

def write_info(info):
    from pathlib import Path
    name=info.get("name")
    file=Path(__file__).parent.parent/"info_container"/f"{name}"/"info.json"
    with open(file,"w",encoding="utf-8") as f:
        json.dump(info,f,ensure_ascii=False,indent=2)
        print(f"{name} json写入成功")


def read_log():
    from pathlib import Path
    file=Path(__file__).parent.parent/"info_container"/"config.txt"
    with open(file,'r',encoding="utf-8") as f:
        return f.read()

def handle_inner(url):
    from pathvalidate import sanitize_filename
    inner_soup = get_soup(url)

    lis = inner_soup.find("ul", attrs={"id": "infobox"}).find_all("li")

    #处理基本信息，动画名，画数，放送时间
    name = sanitize_filename(lis[0].text).replace("中文名 ","")
    if name in read_log().split("\n"):
        print(f"动画 {name} 已被处理过,跳过")
        return
    num = sanitize_filename(lis[1].text).replace("话数 ","")
    time = sanitize_filename(lis[2].text).replace("放送开始 ","")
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
    characters=[]
    characters_soup=inner_soup.find("ul",attrs={"id":"browserItemList"}).find_all("li")
    for character_soup in characters_soup:
        info=character_soup.find("div",attrs={"class":"info"})
        character_job=info.find("p",attrs={"class":"jobs"}).find("span").text.strip()
        if character_job!="主角":
            break

        #人物中文名,照片,cv
        character_name=character_soup.find("a").get("title")
        character_inner_url="https://bgm.tv"+character_soup.find("a").get("href")
        cv_info=info.find("p",attrs={"class":"badge_actor"}).text.strip().replace("\n",": ")
        character={
            "name":character_name,
            "cv_info":cv_info
        }
        characters.append(character)
        #下载人物图片
        character_photo_url=get_soup(character_inner_url).find("div",attrs={"id":"columnCrtA"}).find("a").get("href")
        download_img(character_photo_url,name,character_name)


    #整合信息
    info={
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
        inner_url="https://bgm.tv"+li.find("a").get("href")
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
    main()
#!/usr/bin/env python3
"""
Download and set up ECDICT dictionary database for Typing-Flow project.

Downloads the ECDICT SQLite database, creates indexes and views,
and verifies the installation.
"""

import os
import sys
import sqlite3
import urllib.request
import zipfile
import shutil
import subprocess
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_DIR = os.path.join(BASE_DIR, "database")
ZIP_PATH = os.path.join(DATABASE_DIR, "ecdict-sqlite-28.zip")
DB_PATH = os.path.join(DATABASE_DIR, "ecdict.db")

# Download URLs to try in order
DOWNLOAD_URLS = [
    {
        "url": "https://github.com/skywind3000/ECDICT/releases/download/1.0.28/ecdict-sqlite-28.zip",
        "name": "GitHub direct",
    },
    {
        "url": "https://ghgo.xyz/https://github.com/skywind3000/ECDICT/releases/download/1.0.28/ecdict-sqlite-28.zip",
        "name": "ghgo.xyz mirror",
    },
    {
        "url": "https://mirror.ghproxy.com/https://github.com/skywind3000/ECDICT/releases/download/1.0.28/ecdict-sqlite-28.zip",
        "name": "ghproxy mirror",
    },
]


def download_with_urllib(url, dest, timeout=120):
    """Download a file using urllib with progress display."""
    print(f"  Downloading from: {url}")
    print(f"  Saving to: {dest}")

    def report_progress(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            pct = min(downloaded * 100 / total_size, 100)
            mb_down = downloaded / (1024 * 1024)
            mb_total = total_size / (1024 * 1024)
            sys.stdout.write(
                f"\r  Progress: {pct:.1f}% ({mb_down:.1f}/{mb_total:.1f} MB)"
            )
            sys.stdout.flush()

    urllib.request.urlretrieve(url, dest, reporthook=report_progress)
    print()  # newline after progress


def try_huggingface(dest):
    """Try downloading via Hugging Face."""
    print("  Trying Hugging Face...")

    # Try direct HF URL for ECDICT
    hf_urls = [
        "https://huggingface.co/datasets/skywind3000/ECDICT/resolve/main/ecdict-sqlite-28.zip",
    ]
    for url in hf_urls:
        try:
            download_with_urllib(url, dest, timeout=180)
            return True
        except Exception as e:
            print(f"  HF download failed: {e}")
            continue

    # Try huggingface-cli as fallback
    try:
        print("  Trying huggingface-cli...")
        result = subprocess.run(
            ["huggingface-cli", "download", "skywind3000/ECDICT", "ecdict-sqlite-28.zip",
             "--local-dir", DATABASE_DIR, "--local-dir-use-symlinks", "False"],
            capture_output=True, text=True, timeout=300,
        )
        if result.returncode == 0 and os.path.exists(dest):
            print("  huggingface-cli download succeeded")
            return True
        else:
            print(f"  huggingface-cli failed: {result.stderr}")
    except FileNotFoundError:
        print("  huggingface-cli not installed, skipping")
    except Exception as e:
        print(f"  huggingface-cli error: {e}")

    return False


def download_ecdict():
    """Download ECDICT SQLite database, trying multiple sources."""
    if os.path.exists(DB_PATH):
        print(f"[OK] Database already exists at {DB_PATH}")
        return True

    os.makedirs(DATABASE_DIR, exist_ok=True)

    print("=" * 60)
    print("Downloading ECDICT SQLite database...")
    print("=" * 60)

    # Try each URL
    for source in DOWNLOAD_URLS:
        try:
            print(f"\n[Attempt] {source['name']}")
            download_with_urllib(source["url"], ZIP_PATH, timeout=180)
            if os.path.exists(ZIP_PATH) and os.path.getsize(ZIP_PATH) > 1_000_000:
                print(f"  Download succeeded ({os.path.getsize(ZIP_PATH) / (1024*1024):.1f} MB)")
                return unzip_database()
            else:
                print("  Downloaded file too small or missing, trying next...")
                if os.path.exists(ZIP_PATH):
                    os.remove(ZIP_PATH)
        except Exception as e:
            print(f"  Failed: {e}")
            if os.path.exists(ZIP_PATH):
                os.remove(ZIP_PATH)
            continue

    # Try Hugging Face
    print(f"\n[Attempt] Hugging Face sources")
    try:
        if try_huggingface(ZIP_PATH):
            return unzip_database()
    except Exception as e:
        print(f"  HF attempt failed: {e}")

    print("\n[FAIL] All download attempts failed.")
    print("Creating minimal fallback database...")
    return create_fallback_database()


def unzip_database():
    """Unzip the downloaded database and rename."""
    print("\nUnzipping database...")
    try:
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            # Find the .db file in the archive
            db_files = [f for f in zf.namelist() if f.endswith(".db")]
            if not db_files:
                print("  ERROR: No .db file found in archive!")
                return False

            db_file = db_files[0]
            print(f"  Extracting: {db_file}")
            zf.extractall(DATABASE_DIR)

            extracted_path = os.path.join(DATABASE_DIR, db_file)
            if extracted_path != DB_PATH:
                if os.path.exists(DB_PATH):
                    os.remove(DB_PATH)
                shutil.move(extracted_path, DB_PATH)

        # Clean up zip
        if os.path.exists(ZIP_PATH):
            os.remove(ZIP_PATH)

        print(f"  Database saved to: {DB_PATH}")
        print(f"  Size: {os.path.getsize(DB_PATH) / (1024*1024):.1f} MB")
        return True

    except Exception as e:
        print(f"  Unzip failed: {e}")
        return False


def create_fallback_database():
    """Create a minimal fallback database with ~200 common words."""
    print("Creating minimal fallback dictionary...")

    words = [
        ("a", "ə", "art. 一个", 1),
        ("able", "ˈeɪbl", "adj. 能干的；有能力的", 1),
        ("about", "əˈbaʊt", "adv. 大约；到处 | prep. 关于", 1),
        ("above", "əˈbʌv", "prep. 在…之上 | adv. 在上面", 1),
        ("accept", "əkˈsept", "v. 接受；承认", 1),
        ("across", "əˈkrɒs", "adv. 交叉地 | prep. 穿过", 1),
        ("act", "ækt", "v. 行动；表演 | n. 行为", 1),
        ("add", "æd", "v. 增加；添加", 1),
        ("afraid", "əˈfreɪd", "adj. 害怕的；担心的", 1),
        ("after", "ˈɑːftə", "prep. 在…之后 | conj. 在…以后", 1),
        ("again", "əˈɡen", "adv. 又；再", 1),
        ("age", "eɪdʒ", "n. 年龄；时代", 1),
        ("ago", "əˈɡəʊ", "adv. 以前", 1),
        ("agree", "əˈɡriː", "v. 同意；赞成", 1),
        ("air", "eə", "n. 空气；天空", 1),
        ("all", "ɔːl", "adj. 所有的 | adv. 完全地", 1),
        ("allow", "əˈlaʊ", "v. 允许；准许", 1),
        ("also", "ˈɔːlsəʊ", "adv. 也；而且", 1),
        ("always", "ˈɔːlweɪz", "adv. 总是；始终", 1),
        ("among", "əˈmʌŋ", "prep. 在…之中", 1),
        ("ancient", "ˈeɪnʃənt", "adj. 古代的；古老的", 1),
        ("and", "ænd", "conj. 和；与", 1),
        ("anger", "ˈæŋɡə", "n. 愤怒；怒气", 1),
        ("answer", "ˈɑːnsə", "n. 答案 | v. 回答", 1),
        ("any", "ˈeni", "adj. 任何的 | pron. 任何一个", 1),
        ("appear", "əˈpɪə", "v. 出现；似乎", 1),
        ("apple", "ˈæpl", "n. 苹果", 1),
        ("area", "ˈeəriə", "n. 区域；面积", 1),
        ("arm", "ɑːm", "n. 手臂；武器", 1),
        ("art", "ɑːt", "n. 艺术；美术", 1),
        ("ask", "ɑːsk", "v. 问；要求", 1),
        ("away", "əˈweɪ", "adv. 离开；远离", 1),
        ("baby", "ˈbeɪbi", "n. 婴儿", 1),
        ("back", "bæk", "n. 背部 | adv. 回来", 1),
        ("bad", "bæd", "adj. 坏的；不好的", 1),
        ("bag", "bæɡ", "n. 袋子；包", 1),
        ("ball", "bɔːl", "n. 球；舞会", 1),
        ("bank", "bæŋk", "n. 银行；河岸", 1),
        ("be", "biː", "v. 是；存在", 1),
        ("bear", "beə", "n. 熊 | v. 承受；忍受", 1),
        ("beautiful", "ˈbjuːtɪfl", "adj. 美丽的", 1),
        ("because", "bɪˈkɒz", "conj. 因为", 1),
        ("become", "bɪˈkʌm", "v. 成为；变得", 1),
        ("bed", "bed", "n. 床", 1),
        ("before", "bɪˈfɔː", "prep. 在…之前 | conj. 在…以前", 1),
        ("begin", "bɪˈɡɪn", "v. 开始", 1),
        ("believe", "bɪˈliːv", "v. 相信；认为", 1),
        ("best", "best", "adj. 最好的 | adv. 最好地", 1),
        ("better", "ˈbetə", "adj. 更好的 | adv. 更好地", 1),
        ("between", "bɪˈtwiːn", "prep. 在…之间", 1),
        ("big", "bɪɡ", "adj. 大的", 1),
        ("bird", "bɜːd", "n. 鸟", 1),
        ("black", "blæk", "adj. 黑色的 | n. 黑色", 1),
        ("blue", "bluː", "adj. 蓝色的 | n. 蓝色", 1),
        ("body", "ˈbɒdi", "n. 身体", 1),
        ("book", "bʊk", "n. 书 | v. 预订", 1),
        ("both", "bəʊθ", "adj. 两个的 | pron. 两者", 1),
        ("boy", "bɔɪ", "n. 男孩", 1),
        ("bring", "brɪŋ", "v. 带来", 1),
        ("brother", "ˈbrʌðə", "n. 兄弟", 1),
        ("build", "bɪld", "v. 建造；建筑", 1),
        ("burn", "bɜːn", "v. 燃烧 | n. 烧伤", 1),
        ("busy", "ˈbɪzi", "adj. 忙碌的", 1),
        ("but", "bʌt", "conj. 但是", 1),
        ("buy", "baɪ", "v. 买；购买", 1),
        ("call", "kɔːl", "v. 叫；打电话 | n. 电话", 1),
        ("came", "keɪm", "v. 来(come的过去式)", 1),
        ("can", "kæn", "v. 能；可以 | n. 罐头", 1),
        ("car", "kɑː", "n. 汽车", 1),
        ("care", "keə", "v. 关心 | n. 照顾", 1),
        ("carry", "ˈkæri", "v. 携带；搬运", 1),
        ("case", "keɪs", "n. 情况；案例；箱子", 1),
        ("catch", "kætʃ", "v. 抓住；赶上", 1),
        ("cause", "kɔːz", "n. 原因 | v. 导致", 1),
        ("center", "ˈsentə", "n. 中心", 1),
        ("certain", "ˈsɜːtn", "adj. 某些；确定的", 1),
        ("change", "tʃeɪndʒ", "v. 改变 | n. 变化；零钱", 1),
        ("child", "tʃaɪld", "n. 孩子", 1),
        ("choose", "tʃuːz", "v. 选择", 1),
        ("city", "ˈsɪti", "n. 城市", 1),
        ("class", "klɑːs", "n. 班级；等级", 1),
        ("clean", "kliːn", "adj. 干净的 | v. 打扫", 1),
        ("clear", "klɪə", "adj. 清楚的 | v. 清除", 1),
        ("climb", "klaɪm", "v. 攀爬", 1),
        ("close", "kləʊz", "v. 关闭 | adj. 亲密的；近的", 1),
        ("cloud", "klaʊd", "n. 云", 1),
        ("cold", "kəʊld", "adj. 冷的 | n. 感冒", 1),
        ("come", "kʌm", "v. 来", 1),
        ("common", "ˈkɒmən", "adj. 常见的；普通的", 1),
        ("company", "ˈkʌmpəni", "n. 公司；陪伴", 1),
        ("complete", "kəmˈpliːt", "adj. 完整的 | v. 完成", 1),
        ("condition", "kənˈdɪʃn", "n. 条件；状况", 1),
        ("control", "kənˈtrəʊl", "v. 控制 | n. 控制", 1),
        ("cook", "kʊk", "v. 烹饪 | n. 厨师", 1),
        ("cool", "kuːl", "adj. 凉爽的；酷的", 1),
        ("copy", "ˈkɒpi", "v. 复制 | n. 副本", 1),
        ("corner", "ˈkɔːnə", "n. 角落；拐角", 1),
        ("cost", "kɒst", "v. 花费 | n. 费用", 1),
        ("could", "kʊd", "v. 能(c过去式)", 1),
        ("country", "ˈkʌntri", "n. 国家；农村", 1),
        ("cover", "ˈkʌvə", "v. 覆盖 | n. 封面", 1),
        ("create", "kriːˈeɪt", "v. 创造；创建", 1),
        ("cross", "krɒs", "v. 穿过 | n. 十字", 1),
        ("cry", "kraɪ", "v. 哭；叫", 1),
        ("cut", "kʌt", "v. 切；割", 1),
        ("dance", "dɑːns", "v. 跳舞 | n. 舞蹈", 1),
        ("danger", "ˈdeɪndʒə", "n. 危险", 1),
        ("day", "deɪ", "n. 天；白天", 1),
        ("dead", "ded", "adj. 死的", 1),
        ("decide", "dɪˈsaɪd", "v. 决定", 1),
        ("deep", "diːp", "adj. 深的", 1),
        ("develop", "dɪˈveləp", "v. 发展；开发", 1),
        ("die", "daɪ", "v. 死亡", 1),
        ("different", "ˈdɪfrənt", "adj. 不同的", 1),
        ("difficult", "ˈdɪfɪkəlt", "adj. 困难的", 1),
        ("do", "duː", "v. 做", 1),
        ("dog", "dɒɡ", "n. 狗", 1),
        ("door", "dɔː", "n. 门", 1),
        ("down", "daʊn", "adv. 向下 | prep. 沿着", 1),
        ("draw", "drɔː", "v. 画；拉", 1),
        ("dream", "driːm", "n. 梦想 | v. 做梦", 1),
        ("dress", "dres", "n. 连衣裙 | v. 穿衣", 1),
        ("drink", "drɪŋk", "v. 喝 | n. 饮料", 1),
        ("drive", "draɪv", "v. 驾驶", 1),
        ("drop", "drɒp", "v. 掉落；丢下", 1),
        ("dry", "draɪ", "adj. 干的 | v. 弄干", 1),
        ("during", "ˈdjʊərɪŋ", "prep. 在…期间", 1),
        ("each", "iːtʃ", "adj. 每个 | pron. 各自", 1),
        ("early", "ˈɜːli", "adj. 早的 | adv. 早", 1),
        ("earth", "ɜːθ", "n. 地球；土地", 1),
        ("east", "iːst", "n. 东方 | adj. 东方的", 1),
        ("easy", "ˈiːzi", "adj. 容易的", 1),
        ("eat", "iːt", "v. 吃", 1),
        ("effect", "ɪˈfekt", "n. 效果；影响", 1),
        ("egg", "eɡ", "n. 鸡蛋", 1),
        ("eight", "eɪt", "num. 八", 1),
        ("else", "els", "adv. 其他；否则", 1),
        ("end", "end", "n. 结尾 | v. 结束", 1),
        ("enemy", "ˈenəmi", "n. 敌人", 1),
        ("energy", "ˈenədʒi", "n. 能量；精力", 1),
        ("enjoy", "ɪnˈdʒɔɪ", "v. 享受；欣赏", 1),
        ("enough", "ɪˈnʌf", "adj. 足够的 | adv. 足够地", 1),
        ("enter", "ˈentə", "v. 进入", 1),
        ("equal", "ˈiːkwəl", "adj. 相等的", 1),
        ("even", "ˈiːvn", "adv. 甚至 | adj. 平的", 1),
        ("evening", "ˈiːvnɪŋ", "n. 晚上", 1),
        ("ever", "ˈevə", "adv. 曾经；永远", 1),
        ("every", "ˈevri", "adj. 每一个的", 1),
        ("example", "ɪɡˈzɑːmpl", "n. 例子；榜样", 1),
        ("exercise", "ˈeksəsaɪz", "n. 练习；锻炼", 1),
        ("expect", "ɪkˈspekt", "v. 期望；预期", 1),
        ("experience", "ɪkˈspɪəriəns", "n. 经验；经历", 1),
        ("eye", "aɪ", "n. 眼睛", 1),
        ("face", "feɪs", "n. 脸 | v. 面对", 1),
        ("fact", "fækt", "n. 事实", 1),
        ("fail", "feɪl", "v. 失败", 1),
        ("fall", "fɔːl", "v. 落下 | n. 秋天", 1),
        ("family", "ˈfæməli", "n. 家庭", 1),
        ("far", "fɑː", "adj. 远的 | adv. 远", 1),
        ("fast", "fɑːst", "adj. 快的 | adv. 快地", 1),
        ("father", "ˈfɑːðə", "n. 父亲", 1),
        ("feel", "fiːl", "v. 感觉", 1),
        ("few", "fjuː", "adj. 很少的", 1),
        ("field", "fiːld", "n. 田地；领域", 1),
        ("fight", "faɪt", "v. 打架；战斗", 1),
        ("fill", "fɪl", "v. 填满", 1),
        ("final", "ˈfaɪnl", "adj. 最后的", 1),
        ("find", "faɪnd", "v. 找到；发现", 1),
        ("fine", "faɪn", "adj. 好的；精细的", 1),
        ("finger", "ˈfɪŋɡə", "n. 手指", 1),
        ("finish", "ˈfɪnɪʃ", "v. 完成", 1),
        ("fire", "faɪə", "n. 火 | v. 解雇；开火", 1),
        ("first", "fɜːst", "adj. 第一的 | adv. 首先", 1),
        ("fish", "fɪʃ", "n. 鱼", 1),
        ("five", "faɪv", "num. 五", 1),
        ("floor", "flɔː", "n. 地板；楼层", 1),
        ("fly", "flaɪ", "v. 飞 | n. 苍蝇", 1),
        ("follow", "ˈfɒləʊ", "v. 跟随；遵循", 1),
        ("food", "fuːd", "n. 食物", 1),
        ("foot", "fʊt", "n. 脚；英尺", 1),
        ("for", "fɔː", "prep. 为了；因为", 1),
        ("force", "fɔːs", "n. 力量 | v. 强迫", 1),
        ("foreign", "ˈfɒrɪn", "adj. 外国的", 1),
        ("forget", "fəˈɡet", "v. 忘记", 1),
        ("form", "fɔːm", "n. 形式；表格 | v. 形成", 1),
        ("forward", "ˈfɔːwəd", "adv. 向前", 1),
        ("found", "faʊnd", "v. 发现(find过去式) | 建立", 1),
        ("four", "fɔː", "num. 四", 1),
        ("free", "friː", "adj. 自由的；免费的", 1),
        ("friend", "frend", "n. 朋友", 1),
        ("from", "frɒm", "prep. 从；来自", 1),
        ("full", "fʊl", "adj. 满的；完整的", 1),
        ("game", "ɡeɪm", "n. 游戏；比赛", 1),
        ("garden", "ˈɡɑːdn", "n. 花园", 1),
        ("general", "ˈdʒenərəl", "adj. 一般的；普遍的 | n. 将军", 1),
        ("get", "ɡet", "v. 得到；变得", 1),
        ("girl", "ɡɜːl", "n. 女孩", 1),
        ("give", "ɡɪv", "v. 给", 1),
        ("glad", "ɡlæd", "adj. 高兴的", 1),
        ("glass", "ɡlɑːs", "n. 玻璃；杯子", 1),
        ("go", "ɡəʊ", "v. 去", 1),
        ("gold", "ɡəʊld", "n. 黄金 | adj. 金色的", 1),
        ("good", "ɡʊd", "adj. 好的", 1),
        ("government", "ˈɡʌvənmənt", "n. 政府", 1),
        ("grass", "ɡrɑːs", "n. 草", 1),
        ("great", "ɡreɪt", "adj. 伟大的；好的", 1),
        ("green", "ɡriːn", "adj. 绿色的", 1),
        ("ground", "ɡraʊnd", "n. 地面", 1),
        ("group", "ɡruːp", "n. 群；组", 1),
        ("grow", "ɡrəʊ", "v. 生长；增长", 1),
        ("guess", "ɡes", "v. 猜测", 1),
        ("hair", "heə", "n. 头发", 1),
        ("half", "hɑːf", "n. 一半", 1),
        ("hand", "hænd", "n. 手", 1),
        ("happen", "ˈhæpən", "v. 发生", 1),
        ("happy", "ˈhæpi", "adj. 快乐的", 1),
        ("hard", "hɑːd", "adj. 困难的；硬的 | adv. 努力地", 1),
        ("have", "hæv", "v. 有", 1),
        ("head", "hed", "n. 头", 1),
        ("hear", "hɪə", "v. 听到", 1),
        ("heart", "hɑːt", "n. 心；心脏", 1),
        ("heat", "hiːt", "n. 热 | v. 加热", 1),
        ("heavy", "ˈhevi", "adj. 重的", 1),
        ("help", "help", "v. 帮助 | n. 帮助", 1),
        ("here", "hɪə", "adv. 这里", 1),
        ("high", "haɪ", "adj. 高的", 1),
        ("hill", "hɪl", "n. 小山", 1),
        ("history", "ˈhɪstri", "n. 历史", 1),
        ("hit", "hɪt", "v. 打；击", 1),
        ("hold", "həʊld", "v. 拿住；举行", 1),
        ("hole", "həʊl", "n. 洞", 1),
        ("home", "həʊm", "n. 家 | adv. 回家", 1),
        ("hope", "həʊp", "v. 希望 | n. 希望", 1),
        ("horse", "hɔːs", "n. 马", 1),
        ("hospital", "ˈhɒspɪtl", "n. 医院", 1),
        ("hot", "hɒt", "adj. 热的", 1),
        ("hour", "aʊə", "n. 小时", 1),
        ("house", "haʊs", "n. 房子", 1),
        ("how", "haʊ", "adv. 怎样；多么", 1),
        ("human", "ˈhjuːmən", "adj. 人类的 | n. 人", 1),
        ("hundred", "ˈhʌndrəd", "num. 一百", 1),
        ("hunger", "ˈhʌŋɡə", "n. 饥饿", 1),
        ("hurry", "ˈhʌri", "v. 匆忙 | n. 匆忙", 1),
        ("hurt", "hɜːt", "v. 受伤；伤害", 1),
        ("idea", "aɪˈdɪə", "n. 想法；主意", 1),
        ("if", "ɪf", "conj. 如果", 1),
        ("imagine", "ɪˈmædʒɪn", "v. 想象", 1),
        ("important", "ɪmˈpɔːtənt", "adj. 重要的", 1),
        ("impossible", "ɪmˈpɒsəbl", "adj. 不可能的", 1),
        ("include", "ɪnˈkluːd", "v. 包括", 1),
        ("increase", "ɪnˈkriːs", "v. 增加", 1),
        ("industry", "ˈɪndəstri", "n. 工业；行业", 1),
        ("information", "ˌɪnfəˈmeɪʃn", "n. 信息", 1),
        ("inside", "ɪnˈsaɪd", "prep. 在…里面 | adv. 在里面", 1),
        ("interest", "ˈɪntrəst", "n. 兴趣；利益", 1),
        ("into", "ˈɪntuː", "prep. 进入；到…里面", 1),
        ("introduce", "ˌɪntrəˈdjuːs", "v. 介绍；引进", 1),
        ("iron", "ˈaɪən", "n. 铁；熨斗", 1),
        ("island", "ˈaɪlənd", "n. 岛", 1),
        ("join", "dʒɔɪn", "v. 加入；连接", 1),
        ("judge", "dʒʌdʒ", "n. 法官 | v. 判断", 1),
        ("jump", "dʒʌmp", "v. 跳 | n. 跳跃", 1),
        ("just", "dʒʌst", "adv. 只是；刚才", 1),
        ("keep", "kiːp", "v. 保持；保留", 1),
        ("key", "kiː", "n. 钥匙；关键", 1),
        ("kill", "kɪl", "v. 杀死", 1),
        ("kind", "kaɪnd", "adj. 善良的 | n. 种类", 1),
        ("king", "kɪŋ", "n. 国王", 1),
        ("kitchen", "ˈkɪtʃɪn", "n. 厨房", 1),
        ("knee", "niː", "n. 膝盖", 1),
        ("know", "nəʊ", "v. 知道；认识", 1),
        ("lady", "ˈleɪdi", "n. 女士", 1),
        ("land", "lænd", "n. 陆地 | v. 着陆", 1),
        ("language", "ˈlæŋɡwɪdʒ", "n. 语言", 1),
        ("large", "lɑːdʒ", "adj. 大的", 1),
        ("last", "lɑːst", "adj. 最后的 | v. 持续", 1),
        ("late", "leɪt", "adj. 迟的 | adv. 晚", 1),
        ("laugh", "lɑːf", "v. 笑 | n. 笑声", 1),
        ("law", "lɔː", "n. 法律", 1),
        ("lay", "leɪ", "v. 放置；下蛋", 1),
        ("lead", "liːd", "v. 领导 | n. 领先", 1),
        ("learn", "lɜːn", "v. 学习", 1),
        ("least", "liːst", "adj. 最少的 | adv. 最少", 1),
        ("leave", "liːv", "v. 离开；留下", 1),
        ("left", "left", "adj. 左边的 | n. 左边", 1),
        ("length", "leŋθ", "n. 长度", 1),
        ("less", "les", "adj. 较少的", 1),
        ("lesson", "ˈlesn", "n. 课；教训", 1),
        ("let", "let", "v. 让；允许", 1),
        ("letter", "ˈletə", "n. 信；字母", 1),
        ("level", "ˈlevl", "n. 水平；等级", 1),
        ("liberty", "ˈlɪbəti", "n. 自由", 1),
        ("lie", "laɪ", "v. 躺；说谎 | n. 谎言", 1),
        ("life", "laɪf", "n. 生活；生命", 1),
        ("lift", "lɪft", "v. 举起 | n. 电梯", 1),
        ("light", "laɪt", "n. 光 | adj. 轻的", 1),
        ("like", "laɪk", "v. 喜欢 | prep. 像", 1),
        ("limit", "ˈlɪmɪt", "n. 限制 | v. 限制", 1),
        ("line", "laɪn", "n. 线；排", 1),
        ("listen", "ˈlɪsn", "v. 听", 1),
        ("little", "ˈlɪtl", "adj. 小的 | adv. 很少地", 1),
        ("live", "lɪv", "v. 生活；住", 1),
        ("long", "lɒŋ", "adj. 长的", 1),
        ("look", "lʊk", "v. 看 | n. 外表", 1),
        ("lose", "luːz", "v. 失去；输", 1),
        ("loss", "lɒs", "n. 损失", 1),
        ("love", "lʌv", "v. 爱 | n. 爱", 1),
        ("low", "ləʊ", "adj. 低的", 1),
        ("luck", "lʌk", "n. 运气", 1),
        ("machine", "məˈʃiːn", "n. 机器", 1),
        ("main", "meɪn", "adj. 主要的", 1),
        ("make", "meɪk", "v. 制造；使", 1),
        ("man", "mæn", "n. 男人；人类", 1),
        ("manner", "ˈmænə", "n. 方式；礼貌", 1),
        ("many", "ˈmeni", "adj. 许多", 1),
        ("map", "mæp", "n. 地图", 1),
        ("march", "mɑːtʃ", "v. 行军 | n. 三月", 1),
        ("mark", "mɑːk", "n. 标记；分数 | v. 标记", 1),
        ("market", "ˈmɑːkɪt", "n. 市场", 1),
        ("mass", "mæs", "n. 质量；大量", 1),
        ("master", "ˈmɑːstə", "n. 主人；大师", 1),
        ("match", "mætʃ", "n. 比赛；火柴 | v. 匹配", 1),
        ("matter", "ˈmætə", "n. 事情；物质 | v. 要紧", 1),
        ("may", "meɪ", "v. 可以；可能", 1),
        ("mean", "miːn", "v. 意味着 | adj. 刻薄的", 1),
        ("measure", "ˈmeʒə", "v. 测量 | n. 措施", 1),
        ("meet", "miːt", "v. 遇见；满足", 1),
        ("member", "ˈmembə", "n. 成员", 1),
        ("memory", "ˈmeməri", "n. 记忆；内存", 1),
        ("method", "ˈmeθəd", "n. 方法", 1),
        ("middle", "ˈmɪdl", "n. 中间 | adj. 中间的", 1),
        ("might", "maɪt", "v. 可能 | n. 力量", 1),
        ("mile", "maɪl", "n. 英里", 1),
        ("mind", "maɪnd", "n. 头脑；心思 | v. 介意", 1),
        ("minute", "ˈmɪnɪt", "n. 分钟", 1),
        ("miss", "mɪs", "v. 想念；错过", 1),
        ("model", "ˈmɒdl", "n. 模型；模特", 1),
        ("modern", "ˈmɒdn", "adj. 现代的", 1),
        ("moment", "ˈməʊmənt", "n. 片刻；时刻", 1),
        ("money", "ˈmʌni", "n. 钱", 1),
        ("month", "mʌnθ", "n. 月", 1),
        ("moon", "muːn", "n. 月亮", 1),
        ("morning", "ˈmɔːnɪŋ", "n. 早上", 1),
        ("mother", "ˈmʌðə", "n. 母亲", 1),
        ("motion", "ˈməʊʃn", "n. 运动；动议", 1),
        ("mountain", "ˈmaʊntɪn", "n. 山", 1),
        ("mouth", "maʊθ", "n. 嘴", 1),
        ("move", "muːv", "v. 移动；感动", 1),
        ("much", "mʌtʃ", "adj. 许多的 | adv. 非常", 1),
        ("music", "ˈmjuːzɪk", "n. 音乐", 1),
        ("must", "mʌst", "v. 必须", 1),
        ("name", "neɪm", "n. 名字 | v. 命名", 1),
        ("nation", "ˈneɪʃn", "n. 国家；民族", 1),
        ("natural", "ˈnætʃrəl", "adj. 自然的", 1),
        ("nature", "ˈneɪtʃə", "n. 自然；本性", 1),
        ("near", "nɪə", "adj. 近的 | adv. 附近", 1),
        ("necessary", "ˈnesəsəri", "adj. 必要的", 1),
        ("need", "niːd", "v. 需要 | n. 需要", 1),
        ("never", "ˈnevə", "adv. 从不", 1),
        ("new", "njuː", "adj. 新的", 1),
        ("news", "njuːz", "n. 新闻", 1),
        ("next", "nekst", "adj. 下一个的 | adv. 接下来", 1),
        ("night", "naɪt", "n. 夜晚", 1),
        ("nine", "naɪn", "num. 九", 1),
        ("no", "nəʊ", "adv. 不 | adj. 没有的", 1),
        ("noise", "nɔɪz", "n. 噪音", 1),
        ("none", "nʌn", "pron. 没有一个", 1),
        ("normal", "ˈnɔːml", "adj. 正常的", 1),
        ("north", "nɔːθ", "n. 北方", 1),
        ("nose", "nəʊz", "n. 鼻子", 1),
        ("not", "nɒt", "adv. 不", 1),
        ("nothing", "ˈnʌθɪŋ", "pron. 什么也没有", 1),
        ("notice", "ˈnəʊtɪs", "v. 注意到 | n. 通知", 1),
        ("now", "naʊ", "adv. 现在", 1),
        ("number", "ˈnʌmbə", "n. 数字；号码", 1),
        ("object", "ˈɒbdʒɪkt", "n. 物体；目标", 1),
        ("observe", "əbˈzɜːv", "v. 观察", 1),
        ("ocean", "ˈəʊʃn", "n. 海洋", 1),
        ("of", "ɒv", "prep. …的", 1),
        ("off", "ɒf", "adv. 离开 | prep. 从…离开", 1),
        ("offer", "ˈɒfə", "v. 提供 | n. 提议", 1),
        ("office", "ˈɒfɪs", "n. 办公室", 1),
        ("often", "ˈɒfn", "adv. 经常", 1),
        ("old", "əʊld", "adj. 老的；旧的", 1),
        ("once", "wʌns", "adv. 一次；曾经", 1),
        ("one", "wʌn", "num. 一", 1),
        ("only", "ˈəʊnli", "adj. 唯一的 | adv. 只", 1),
        ("open", "ˈəʊpən", "adj. 开着的 | v. 打开", 1),
        ("opinion", "əˈpɪnjən", "n. 意见；看法", 1),
        ("opposite", "ˈɒpəzɪt", "adj. 对面的 | n. 对立面", 1),
        ("or", "ɔː", "conj. 或者", 1),
        ("order", "ˈɔːdə", "n. 顺序；订单 | v. 命令；订购", 1),
        ("other", "ˈʌðə", "adj. 其他的 | pron. 另一个", 1),
        ("our", "aʊə", "pron. 我们的", 1),
        ("out", "aʊt", "adv. 出外；在外面", 1),
        ("outside", "ˌaʊtˈsaɪd", "n. 外面 | adv. 在外面", 1),
        ("over", "ˈəʊvə", "prep. 在…之上 | adv. 结束", 1),
        ("own", "əʊn", "adj. 自己的 | v. 拥有", 1),
        ("page", "peɪdʒ", "n. 页", 1),
        ("pain", "peɪn", "n. 疼痛", 1),
        ("paper", "ˈpeɪpə", "n. 纸；论文", 1),
        ("parent", "ˈpeərənt", "n. 父母", 1),
        ("part", "pɑːt", "n. 部分", 1),
        ("party", "ˈpɑːti", "n. 聚会；政党", 1),
        ("pass", "pɑːs", "v. 经过；通过", 1),
        ("past", "pɑːst", "adj. 过去的 | n. 过去", 1),
        ("path", "pɑːθ", "n. 路径；小路", 1),
        ("pay", "peɪ", "v. 付款", 1),
        ("peace", "piːs", "n. 和平", 1),
        ("people", "ˈpiːpl", "n. 人们", 1),
        ("perfect", "ˈpɜːfɪkt", "adj. 完美的", 1),
        ("perhaps", "pəˈhæps", "adv. 也许", 1),
        ("period", "ˈpɪəriəd", "n. 时期；句号", 1),
        ("person", "ˈpɜːsn", "n. 人", 1),
        ("picture", "ˈpɪktʃə", "n. 图片；画", 1),
        ("piece", "piːs", "n. 块；片；件", 1),
        ("place", "pleɪs", "n. 地方 | v. 放置", 1),
        ("plan", "plæn", "n. 计划 | v. 计划", 1),
        ("plant", "plɑːnt", "n. 植物；工厂 | v. 种植", 1),
        ("play", "pleɪ", "v. 玩；演奏 | n. 戏剧", 1),
        ("please", "pliːz", "v. 请；使高兴", 1),
        ("point", "pɔɪnt", "n. 点；要点 | v. 指向", 1),
        ("poor", "pɔː", "adj. 贫穷的；可怜的", 1),
        ("popular", "ˈpɒpjələ", "adj. 流行的；受欢迎的", 1),
        ("position", "pəˈzɪʃn", "n. 位置；职位", 1),
        ("possible", "ˈpɒsəbl", "adj. 可能的", 1),
        ("power", "ˈpaʊə", "n. 力量；权力", 1),
        ("practice", "ˈpræktɪs", "n. 练习 | v. 练习", 1),
        ("prepare", "prɪˈpeə", "v. 准备", 1),
        ("present", "ˈpreznt", "adj. 出席的 | n. 礼物；现在", 1),
        ("president", "ˈprezɪdənt", "n. 总统；主席", 1),
        ("press", "pres", "v. 按；压 | n. 新闻界", 1),
        ("pretty", "ˈprɪti", "adj. 漂亮的 | adv. 相当", 1),
        ("prevent", "prɪˈvent", "v. 预防；阻止", 1),
        ("price", "praɪs", "n. 价格", 1),
        ("prince", "prɪns", "n. 王子", 1),
        ("prison", "ˈprɪzn", "n. 监狱", 1),
        ("private", "ˈpraɪvət", "adj. 私人的", 1),
        ("problem", "ˈprɒbləm", "n. 问题", 1),
        ("produce", "prəˈdjuːs", "v. 生产", 1),
        ("product", "ˈprɒdʌkt", "n. 产品", 1),
        ("program", "ˈprəʊɡræm", "n. 程序；节目", 1),
        ("promise", "ˈprɒmɪs", "v. 承诺 | n. 承诺", 1),
        ("proper", "ˈprɒpə", "adj. 适当的", 1),
        ("protect", "prəˈtekt", "v. 保护", 1),
        ("prove", "pruːv", "v. 证明", 1),
        ("provide", "prəˈvaɪd", "v. 提供", 1),
        ("public", "ˈpʌblɪk", "adj. 公共的", 1),
        ("pull", "pʊl", "v. 拉", 1),
        ("purpose", "ˈpɜːpəs", "n. 目的", 1),
        ("push", "pʊʃ", "v. 推", 1),
        ("put", "pʊt", "v. 放；放置", 1),
        ("quality", "ˈkwɒləti", "n. 质量", 1),
        ("question", "ˈkwestʃən", "n. 问题", 1),
        ("quick", "kwɪk", "adj. 快的", 1),
        ("quiet", "ˈkwaɪət", "adj. 安静的", 1),
        ("quite", "kwaɪt", "adv. 相当；十分", 1),
        ("race", "reɪs", "n. 种族；比赛", 1),
        ("radio", "ˈreɪdiəʊ", "n. 收音机", 1),
        ("rain", "reɪn", "n. 雨 | v. 下雨", 1),
        ("raise", "reɪz", "v. 举起；提高", 1),
        ("range", "reɪndʒ", "n. 范围", 1),
        ("rapid", "ˈræpɪd", "adj. 快速的", 1),
        ("reach", "riːtʃ", "v. 到达；伸手", 1),
        ("read", "riːd", "v. 读", 1),
        ("ready", "ˈredi", "adj. 准备好的", 1),
        ("real", "rɪəl", "adj. 真实的", 1),
        ("reason", "ˈriːzn", "n. 原因；理由", 1),
        ("receive", "rɪˈsiːv", "v. 收到", 1),
        ("record", "ˈrekɔːd", "n. 记录 | v. 记录", 1),
        ("red", "red", "adj. 红色的 | n. 红色", 1),
        ("remember", "rɪˈmembə", "v. 记住", 1),
        ("repeat", "rɪˈpiːt", "v. 重复", 1),
        ("report", "rɪˈpɔːt", "n. 报告 | v. 报告", 1),
        ("require", "rɪˈkwaɪə", "v. 要求；需要", 1),
        ("respect", "rɪˈspekt", "v. 尊重 | n. 尊重", 1),
        ("rest", "rest", "n. 休息 | v. 休息", 1),
        ("result", "rɪˈzʌlt", "n. 结果", 1),
        ("return", "rɪˈtɜːn", "v. 返回 | n. 返回", 1),
        ("rich", "rɪtʃ", "adj. 富有的；丰富的", 1),
        ("ride", "raɪd", "v. 骑 | n. 骑", 1),
        ("right", "raɪt", "adj. 正确的；右边的 | n. 权利", 1),
        ("ring", "rɪŋ", "n. 戒指；铃声 | v. 按铃", 1),
        ("rise", "raɪz", "v. 上升 | n. 上升", 1),
        ("river", "ˈrɪvə", "n. 河", 1),
        ("road", "rəʊd", "n. 道路", 1),
        ("rock", "rɒk", "n. 岩石 | v. 摇晃", 1),
        ("role", "rəʊl", "n. 角色", 1),
        ("room", "ruːm", "n. 房间；空间", 1),
        ("rule", "ruːl", "n. 规则 | v. 统治", 1),
        ("run", "rʌn", "v. 跑；经营", 1),
        ("safe", "seɪf", "adj. 安全的", 1),
        ("salt", "sɔːlt", "n. 盐", 1),
        ("same", "seɪm", "adj. 相同的", 1),
        ("sand", "sænd", "n. 沙", 1),
        ("save", "seɪv", "v. 救；节省", 1),
        ("say", "seɪ", "v. 说", 1),
        ("school", "skuːl", "n. 学校", 1),
        ("science", "ˈsaɪəns", "n. 科学", 1),
        ("sea", "siː", "n. 海", 1),
        ("search", "sɜːtʃ", "v. 搜索 | n. 搜索", 1),
        ("season", "ˈsiːzn", "n. 季节", 1),
        ("seat", "siːt", "n. 座位", 1),
        ("second", "ˈsekənd", "num. 第二 | n. 秒", 1),
        ("secret", "ˈsiːkrɪt", "adj. 秘密的 | n. 秘密", 1),
        ("see", "siː", "v. 看见", 1),
        ("seem", "siːm", "v. 似乎", 1),
        ("sell", "sel", "v. 卖", 1),
        ("send", "send", "v. 发送", 1),
        ("sense", "sens", "n. 感觉；意义", 1),
        ("sentence", "ˈsentəns", "n. 句子", 1),
        ("serve", "sɜːv", "v. 服务", 1),
        ("set", "set", "v. 设置 | n. 一套", 1),
        ("settle", "ˈsetl", "v. 解决；定居", 1),
        ("seven", "ˈsevn", "num. 七", 1),
        ("shadow", "ˈʃædəʊ", "n. 影子", 1),
        ("shape", "ʃeɪp", "n. 形状", 1),
        ("share", "ʃeə", "v. 分享 | n. 份额", 1),
        ("sharp", "ʃɑːp", "adj. 尖锐的；锋利的", 1),
        ("she", "ʃiː", "pron. 她", 1),
        ("ship", "ʃɪp", "n. 船", 1),
        ("shirt", "ʃɜːt", "n. 衬衫", 1),
        ("shoe", "ʃuː", "n. 鞋", 1),
        ("shoot", "ʃuːt", "v. 射击；拍摄", 1),
        ("shop", "ʃɒp", "n. 商店", 1),
        ("short", "ʃɔːt", "adj. 短的；矮的", 1),
        ("should", "ʃʊd", "v. 应该", 1),
        ("shoulder", "ˈʃəʊldə", "n. 肩膀", 1),
        ("shout", "ʃaʊt", "v. 喊 | n. 呼喊", 1),
        ("show", "ʃəʊ", "v. 展示 | n. 表演", 1),
        ("shut", "ʃʌt", "v. 关闭", 1),
        ("sick", "sɪk", "adj. 生病的", 1),
        ("side", "saɪd", "n. 边；侧面", 1),
        ("sign", "saɪn", "n. 标志；签名 | v. 签名", 1),
        ("simple", "ˈsɪmpl", "adj. 简单的", 1),
        ("since", "sɪns", "prep. 自从 | conj. 既然", 1),
        ("sing", "sɪŋ", "v. 唱歌", 1),
        ("sister", "ˈsɪstə", "n. 姐妹", 1),
        ("sit", "sɪt", "v. 坐", 1),
        ("situation", "ˌsɪtʃuˈeɪʃn", "n. 情况；局势", 1),
        ("six", "sɪks", "num. 六", 1),
        ("size", "saɪz", "n. 尺寸；大小", 1),
        ("skill", "skɪl", "n. 技能", 1),
        ("sleep", "sliːp", "v. 睡觉 | n. 睡眠", 1),
        ("slow", "sləʊ", "adj. 慢的", 1),
        ("small", "smɔːl", "adj. 小的", 1),
        ("smile", "smaɪl", "v. 微笑 | n. 微笑", 1),
        ("snow", "snəʊ", "n. 雪 | v. 下雪", 1),
        ("so", "səʊ", "adv. 如此；所以", 1),
        ("social", "ˈsəʊʃl", "adj. 社会的", 1),
        ("soldier", "ˈsəʊldʒə", "n. 士兵", 1),
        ("some", "sʌm", "adj. 一些 | pron. 一些", 1),
        ("son", "sʌn", "n. 儿子", 1),
        ("song", "sɒŋ", "n. 歌曲", 1),
        ("soon", "suːn", "adv. 不久", 1),
        ("sort", "sɔːt", "n. 种类 | v. 排序", 1),
        ("soul", "səʊl", "n. 灵魂", 1),
        ("sound", "saʊnd", "n. 声音 | v. 听起来", 1),
        ("south", "saʊθ", "n. 南方", 1),
        ("space", "speɪs", "n. 空间；太空", 1),
        ("speak", "spiːk", "v. 说；讲", 1),
        ("special", "ˈspeʃl", "adj. 特别的", 1),
        ("speech", "spiːtʃ", "n. 演讲；语言", 1),
        ("speed", "spiːd", "n. 速度", 1),
        ("spend", "spend", "v. 花费；度过", 1),
        ("spirit", "ˈspɪrɪt", "n. 精神", 1),
        ("spot", "spɒt", "n. 地点；斑点", 1),
        ("spread", "spred", "v. 传播；展开", 1),
        ("spring", "sprɪŋ", "n. 春天；泉水", 1),
        ("square", "skweə", "n. 广场；正方形", 1),
        ("stage", "steɪdʒ", "n. 舞台；阶段", 1),
        ("stand", "stænd", "v. 站；忍受", 1),
        ("star", "stɑː", "n. 星星", 1),
        ("start", "stɑːt", "v. 开始 | n. 开始", 1),
        ("state", "steɪt", "n. 状态；州", 1),
        ("station", "ˈsteɪʃn", "n. 站；车站", 1),
        ("stay", "steɪ", "v. 停留", 1),
        ("steal", "stiːl", "v. 偷", 1),
        ("step", "step", "n. 步骤；脚步 | v. 踏", 1),
        ("stick", "stɪk", "n. 棍子 | v. 粘贴", 1),
        ("still", "stɪl", "adv. 仍然 | adj. 静止的", 1),
        ("stone", "stəʊn", "n. 石头", 1),
        ("stop", "stɒp", "v. 停止 | n. 车站", 1),
        ("store", "stɔː", "n. 商店 | v. 储存", 1),
        ("storm", "stɔːm", "n. 暴风雨", 1),
        ("story", "ˈstɔːri", "n. 故事", 1),
        ("straight", "streɪt", "adj. 直的 | adv. 直接地", 1),
        ("strange", "streɪndʒ", "adj. 奇怪的", 1),
        ("stream", "striːm", "n. 溪流", 1),
        ("street", "striːt", "n. 街道", 1),
        ("strength", "streŋθ", "n. 力量", 1),
        ("strike", "straɪk", "v. 打击；罢工", 1),
        ("string", "strɪŋ", "n. 细绳；字符串", 1),
        ("strong", "strɒŋ", "adj. 强壮的", 1),
        ("structure", "ˈstrʌktʃə", "n. 结构", 1),
        ("student", "ˈstjuːdnt", "n. 学生", 1),
        ("study", "ˈstʌdi", "v. 学习 | n. 研究", 1),
        ("subject", "ˈsʌbdʒɪkt", "n. 科目；主题", 1),
        ("success", "səkˈses", "n. 成功", 1),
        ("such", "sʌtʃ", "adj. 这样的", 1),
        ("sudden", "ˈsʌdn", "adj. 突然的", 1),
        ("suffer", "ˈsʌfə", "v. 遭受", 1),
        ("suggest", "səˈdʒest", "v. 建议", 1),
        ("summer", "ˈsʌmə", "n. 夏天", 1),
        ("sun", "sʌn", "n. 太阳", 1),
        ("support", "səˈpɔːt", "v. 支持 | n. 支持", 1),
        ("sure", "ʃɔː", "adj. 确定的", 1),
        ("surprise", "səˈpraɪz", "n. 惊喜 | v. 使惊讶", 1),
        ("sweet", "swiːt", "adj. 甜的", 1),
        ("swim", "swɪm", "v. 游泳", 1),
        ("system", "ˈsɪstəm", "n. 系统", 1),
        ("table", "ˈteɪbl", "n. 桌子；表格", 1),
        ("take", "teɪk", "v. 拿；带", 1),
        ("talk", "tɔːk", "v. 谈话 | n. 谈话", 1),
        ("tall", "tɔːl", "adj. 高的", 1),
        ("taste", "teɪst", "v. 尝 | n. 味道", 1),
        ("teach", "tiːtʃ", "v. 教", 1),
        ("team", "tiːm", "n. 团队", 1),
        ("tell", "tel", "v. 告诉", 1),
        ("ten", "ten", "num. 十", 1),
        ("test", "test", "n. 测试 | v. 测试", 1),
        ("than", "ðæn", "conj. 比", 1),
        ("that", "ðæt", "pron. 那个 | conj. 以至于", 1),
        ("the", "ðə", "art. 这；那", 1),
        ("their", "ðeə", "pron. 他们的", 1),
        ("them", "ðem", "pron. 他们(宾格)", 1),
        ("then", "ðen", "adv. 然后；那么", 1),
        ("there", "ðeə", "adv. 那里", 1),
        ("these", "ðiːz", "pron. 这些", 1),
        ("they", "ðeɪ", "pron. 他们", 1),
        ("thick", "θɪk", "adj. 厚的；浓的", 1),
        ("thin", "θɪn", "adj. 薄的；瘦的", 1),
        ("thing", "θɪŋ", "n. 东西；事情", 1),
        ("think", "θɪŋk", "v. 想；认为", 1),
        ("third", "θɜːd", "num. 第三", 1),
        ("this", "ðɪs", "pron. 这个", 1),
        ("those", "ðəʊz", "pron. 那些", 1),
        ("thought", "θɔːt", "n. 思想；想法", 1),
        ("thousand", "ˈθaʊzənd", "num. 一千", 1),
        ("three", "θriː", "num. 三", 1),
        ("through", "θruː", "prep. 通过；穿过", 1),
        ("throw", "θrəʊ", "v. 扔", 1),
        ("thus", "ðʌs", "adv. 因此", 1),
        ("time", "taɪm", "n. 时间 | v. 计时", 1),
        ("tiny", "ˈtaɪni", "adj. 极小的", 1),
        ("to", "tuː", "prep. 到；向", 1),
        ("today", "təˈdeɪ", "n. 今天 | adv. 今天", 1),
        ("together", "təˈɡeðə", "adv. 一起", 1),
        ("tomorrow", "təˈmɒrəʊ", "n. 明天 | adv. 明天", 1),
        ("tone", "təʊn", "n. 语调；色调", 1),
        ("tongue", "tʌŋ", "n. 舌头；语言", 1),
        ("tonight", "təˈnaɪt", "n. 今晚 | adv. 今晚", 1),
        ("tool", "tuːl", "n. 工具", 1),
        ("top", "tɒp", "n. 顶部 | adj. 顶部的", 1),
        ("total", "ˈtəʊtl", "adj. 总的 | n. 总数", 1),
        ("touch", "tʌtʃ", "v. 触摸", 1),
        ("toward", "təˈwɔːd", "prep. 朝向", 1),
        ("tower", "ˈtaʊə", "n. 塔", 1),
        ("town", "taʊn", "n. 城镇", 1),
        ("track", "træk", "n. 轨道；小径", 1),
        ("trade", "treɪd", "n. 贸易 | v. 交易", 1),
        ("train", "treɪn", "n. 火车 | v. 训练", 1),
        ("travel", "ˈtrævl", "v. 旅行 | n. 旅行", 1),
        ("tree", "triː", "n. 树", 1),
        ("trial", "ˈtraɪəl", "n. 审判；试验", 1),
        ("trick", "trɪk", "n. 诡计；技巧", 1),
        ("trip", "trɪp", "n. 旅行", 1),
        ("trouble", "ˈtrʌbl", "n. 麻烦", 1),
        ("true", "truː", "adj. 真实的；正确的", 1),
        ("trust", "trʌst", "v. 信任 | n. 信任", 1),
        ("truth", "truːθ", "n. 真理；真相", 1),
        ("try", "traɪ", "v. 尝试", 1),
        ("turn", "tɜːn", "v. 转动 | n. 轮流", 1),
        ("twice", "twaɪs", "adv. 两次", 1),
        ("type", "taɪp", "n. 类型 | v. 打字", 1),
        ("ugly", "ˈʌɡli", "adj. 丑的", 1),
        ("under", "ˈʌndə", "prep. 在…下面", 1),
        ("understand", "ˌʌndəˈstænd", "v. 理解", 1),
        ("union", "ˈjuːnjən", "n. 联盟；工会", 1),
        ("unit", "ˈjuːnɪt", "n. 单位；单元", 1),
        ("unite", "juːˈnaɪt", "v. 联合；团结", 1),
        ("universe", "ˈjuːnɪvɜːs", "n. 宇宙", 1),
        ("unless", "ənˈles", "conj. 除非", 1),
        ("until", "ənˈtɪl", "prep. 直到", 1),
        ("upon", "əˈpɒn", "prep. 在…之上", 1),
        ("upper", "ˈʌpə", "adj. 上面的", 1),
        ("urban", "ˈɜːbən", "adj. 城市的", 1),
        ("use", "juːz", "v. 使用 | n. 用途", 1),
        ("usual", "ˈjuːʒuəl", "adj. 通常的", 1),
        ("valley", "ˈvæli", "n. 山谷", 1),
        ("value", "ˈvæljuː", "n. 价值", 1),
        ("various", "ˈveəriəs", "adj. 各种各样的", 1),
        ("very", "ˈveri", "adv. 非常", 1),
        ("victory", "ˈvɪktəri", "n. 胜利", 1),
        ("view", "vjuː", "n. 视野；观点 | v. 查看", 1),
        ("village", "ˈvɪlɪdʒ", "n. 村庄", 1),
        ("visit", "ˈvɪzɪt", "v. 拜访 | n. 访问", 1),
        ("voice", "vɔɪs", "n. 声音", 1),
        ("vote", "vəʊt", "v. 投票 | n. 投票", 1),
        ("wage", "weɪdʒ", "n. 工资", 1),
        ("wait", "weɪt", "v. 等待", 1),
        ("wake", "weɪk", "v. 醒来", 1),
        ("walk", "wɔːk", "v. 走 | n. 步行", 1),
        ("wall", "wɔːl", "n. 墙", 1),
        ("want", "wɒnt", "v. 想要", 1),
        ("war", "wɔː", "n. 战争", 1),
        ("warm", "wɔːm", "adj. 温暖的", 1),
        ("warn", "wɔːn", "v. 警告", 1),
        ("wash", "wɒʃ", "v. 洗", 1),
        ("waste", "weɪst", "v. 浪费 | n. 废物", 1),
        ("watch", "wɒtʃ", "v. 观看 | n. 手表", 1),
        ("water", "ˈwɔːtə", "n. 水 | v. 浇水", 1),
        ("wave", "weɪv", "n. 波浪 | v. 挥手", 1),
        ("way", "weɪ", "n. 方式；道路", 1),
        ("we", "wiː", "pron. 我们", 1),
        ("weak", "wiːk", "adj. 弱的", 1),
        ("wealth", "welθ", "n. 财富", 1),
        ("weapon", "ˈwepən", "n. 武器", 1),
        ("wear", "weə", "v. 穿；戴", 1),
        ("weather", "ˈweðə", "n. 天气", 1),
        ("week", "wiːk", "n. 周", 1),
        ("weight", "weɪt", "n. 重量", 1),
        ("welcome", "ˈwelkəm", "v. 欢迎 | adj. 受欢迎的", 1),
        ("well", "wel", "adv. 好 | n. 井", 1),
        ("west", "west", "n. 西方", 1),
        ("western", "ˈwestən", "adj. 西方的", 1),
        ("wet", "wet", "adj. 湿的", 1),
        ("what", "wɒt", "pron. 什么", 1),
        ("when", "wen", "adv. 什么时候 | conj. 当…时", 1),
        ("where", "weə", "adv. 在哪里", 1),
        ("whether", "ˈweðə", "conj. 是否", 1),
        ("which", "wɪtʃ", "pron. 哪一个", 1),
        ("while", "waɪl", "conj. 当…时 | n. 一会儿", 1),
        ("white", "waɪt", "adj. 白色的 | n. 白色", 1),
        ("who", "huː", "pron. 谁", 1),
        ("whole", "həʊl", "adj. 整个的", 1),
        ("whose", "huːz", "pron. 谁的", 1),
        ("why", "waɪ", "adv. 为什么", 1),
        ("wide", "waɪd", "adj. 宽的", 1),
        ("wife", "waɪf", "n. 妻子", 1),
        ("wild", "waɪld", "adj. 野生的", 1),
        ("will", "wɪl", "v. 将 | n. 意志；遗嘱", 1),
        ("win", "wɪn", "v. 赢", 1),
        ("wind", "wɪnd", "n. 风", 1),
        ("window", "ˈwɪndəʊ", "n. 窗户", 1),
        ("wine", "waɪn", "n. 葡萄酒", 1),
        ("wing", "wɪŋ", "n. 翅膀", 1),
        ("winter", "ˈwɪntə", "n. 冬天", 1),
        ("wire", "ˈwaɪə", "n. 电线", 1),
        ("wise", "waɪz", "adj. 明智的", 1),
        ("wish", "wɪʃ", "v. 希望 | n. 愿望", 1),
        ("with", "wɪð", "prep. 和；用", 1),
        ("within", "wɪˈðɪn", "prep. 在…之内", 1),
        ("without", "wɪˈðaʊt", "prep. 没有", 1),
        ("woman", "ˈwʊmən", "n. 女人", 1),
        ("wonder", "ˈwʌndə", "v. 想知道 | n. 奇迹", 1),
        ("wood", "wʊd", "n. 木头", 1),
        ("word", "wɜːd", "n. 单词；话", 1),
        ("work", "wɜːk", "v. 工作 | n. 工作", 1),
        ("world", "wɜːld", "n. 世界", 1),
        ("worry", "ˈwʌri", "v. 担心", 1),
        ("worse", "wɜːs", "adj. 更坏的", 1),
        ("worth", "wɜːθ", "adj. 值得的 | n. 价值", 1),
        ("wound", "wuːnd", "n. 伤口", 1),
        ("write", "raɪt", "v. 写", 1),
        ("wrong", "rɒŋ", "adj. 错误的", 1),
        ("yard", "jɑːd", "n. 院子；码", 1),
        ("year", "jɪə", "n. 年", 1),
        ("yellow", "ˈjeləʊ", "adj. 黄色的", 1),
        ("yes", "jes", "adv. 是", 1),
        ("yesterday", "ˈjestədeɪ", "n. 昨天 | adv. 昨天", 1),
        ("yet", "jet", "adv. 还；但是", 1),
        ("you", "juː", "pron. 你", 1),
        ("young", "jʌŋ", "adj. 年轻的", 1),
    ]

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create stardict table with same schema as ECDICT
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stardict (
            id INTEGER PRIMARY KEY,
            word TEXT NOT NULL,
            sword TEXT,
            phonetic TEXT,
            definition TEXT,
            translation TEXT,
            pos TEXT,
            collins INTEGER DEFAULT 0,
            oxford INTEGER DEFAULT 0,
            tag TEXT,
            exchange TEXT,
            bnc INTEGER DEFAULT 0,
            frq INTEGER DEFAULT 0
        )
    """)

    for i, (word, phonetic, translation, oxford) in enumerate(words, 1):
        cursor.execute(
            """INSERT OR IGNORE INTO stardict
               (id, word, sword, phonetic, translation, oxford, tag)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (i, word, word.lower(), phonetic, translation, oxford, "zk"),
        )

    conn.commit()
    conn.close()

    print(f"  Fallback database created with {len(words)} words")
    print(f"  Saved to: {DB_PATH}")
    return True


def setup_database():
    """Create indexes and views in the database."""
    print("\n" + "=" * 60)
    print("Setting up database indexes and views...")
    print("=" * 60)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create index on word column
    print("\n  Creating index idx_word...")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_word ON stardict(word);")
    print("  [OK] Index created")

    # Create basic_words view
    print("  Creating view basic_words...")
    try:
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS basic_words AS
            SELECT word, phonetic, translation, pos
            FROM stardict
            WHERE oxford = 1 OR tag LIKE '%zk%' OR (collins BETWEEN 1 AND 2);
        """)
        print("  [OK] View created")
    except sqlite3.OperationalError as e:
        print(f"  Note: {e}")
        # Try dropping and recreating
        cursor.execute("DROP VIEW IF EXISTS basic_words;")
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS basic_words AS
            SELECT word, phonetic, translation, pos
            FROM stardict
            WHERE oxford = 1 OR tag LIKE '%zk%' OR (collins BETWEEN 1 AND 2);
        """)
        print("  [OK] View recreated")

    conn.commit()
    conn.close()


def verify_database():
    """Verify the database setup by checking counts and sample lookups."""
    print("\n" + "=" * 60)
    print("Verifying database...")
    print("=" * 60)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Total entries
    cursor.execute("SELECT COUNT(*) FROM stardict;")
    total = cursor.fetchone()[0]
    print(f"\n  Total entries:    {total:,}")

    # Sample lookup for "truth"
    cursor.execute(
        "SELECT word, phonetic, translation FROM stardict WHERE word = 'truth';"
    )
    row = cursor.fetchone()
    if row:
        print(f"\n  Sample lookup for 'truth':")
        print(f"    word:        {row[0]}")
        print(f"    phonetic:    {row[1]}")
        print(f"    translation: {row[2]}")
    else:
        print("\n  [WARN] 'truth' not found in database")

    # Count of basic words
    try:
        cursor.execute("SELECT COUNT(*) FROM basic_words;")
        basic_count = cursor.fetchone()[0]
        print(f"\n  Basic words count (Oxford 3000 + zk level): {basic_count:,}")
    except sqlite3.OperationalError as e:
        print(f"\n  [WARN] Could not query basic_words view: {e}")

    # Count of words with phonetic data
    cursor.execute("SELECT COUNT(*) FROM stardict WHERE phonetic IS NOT NULL AND phonetic != '';")
    phonetic_count = cursor.fetchone()[0]
    print(f"  Words with phonetic data: {phonetic_count:,}")

    # Database file size
    db_size = os.path.getsize(DB_PATH) / (1024 * 1024)
    print(f"\n  Database size: {db_size:.1f} MB")

    conn.close()

    print("\n" + "=" * 60)
    print("Database setup complete!")
    print(f"Database location: {DB_PATH}")
    print("=" * 60)


def main():
    print("ECDICT Dictionary Setup for Typing-Flow")
    print(f"Database directory: {DATABASE_DIR}")
    print(f"Python: {sys.executable}")
    print()

    os.makedirs(DATABASE_DIR, exist_ok=True)

    # Step 1: Download database
    if not download_ecdict():
        print("\n[FATAL] Failed to create database!")
        sys.exit(1)

    # Step 2: Create indexes and views
    setup_database()

    # Step 3: Verify
    verify_database()


if __name__ == "__main__":
    main()

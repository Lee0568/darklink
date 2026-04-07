# -*- coding: utf-8 -*-
import argparse
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
import tldextract
from collections import deque
import re
import time
import random
from datetime import datetime
import json
import urllib3
from concurrent.futures import ThreadPoolExecutor, as_completed
import socket
import os
import html
from selenium.webdriver.chrome.service import Service
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

urllib3.disable_warnings()

# ==================== 配置区域 ====================
# 邮件通知配置（需替换为实际SMTP信息）
SMTP_SERVER = "smtp.qq.com"  # SMTP服务器地址
SMTP_PORT = 465               # SMTP端口 (SSL)
SMTP_USER = "xx"  # 发件人邮箱
SMTP_PASS = "xx      # 发件人授权码
RECEIVER_EMAIL = "xxx"  # 收件人邮箱

# 白名单域名
WHITELIST_DOMAINS = {
    'gov.cn', 'org.cn', 'mil.cn', 'ac.cn', 'bj.cn', 'sh.cn', 'qq.com', '163.com', 'bilibili.com', 'weixin.qq.com',
    'ifeng.com', 'sohu.com', 'b23.tv', 'sougou.com', 'vers.cqvip.com', 'xinhuanet.com', 'baidu.com','bjnews.com.cn','autohome.com.cn','liebiao.com','carguide.com.cn','csdn.net','yidianzixun.com','zol.com.cn','zhidx.com','msweekly.com','universitychina.net'
}

# 黑名单关键词（分类更全面）
BLACKLIST = {
    '赌博': ['赌场', '百家乐', '轮盘', '下注', '赌博', '体育投注', '真人娱乐',
           '老虎机', '博彩', '赌球', '澳门赌场', '线上赌场', '赌钱', '押注', '六合彩', '新澳免费资料', '六合皇', '单双中特', '澳门彩正版', '精准一码', '澳门玄机',
           '精准单双', '精准四不像', '三肖三码', '平特心水', '澳门四不像', '跑狗图', '二四六免费资料', '天天彩免费资料', '挑码助手', '49澳门', '刘伯温精选四肖', '另版跑狗图',
           '管家婆资料大全', '特马资料', '一肖一码', '七尾中特', '六肖十八码', '四不像中特', '天天好彩', '澳门精准资料', '澳门论坛资料', '玄机图', '肖中特', '马会传真',
           '精准管家婆', '一波中特', '三码期期准', '六合彩开奖', '平特一肖', '澳门六开彩', '澳门精准单双', '特码诗', '绝杀二肖', '正版挂牌', '白小姐三肖', '中欧体育',
           '凯时KB88', '凯时k66', '利来国际', '千赢国际', '龙八国际', 'k8凯发', 'w66利来', '凯发国际', '尊龙凯时', 'Bwin必赢', '凯时国际', '利来w66',
           'B体育平台', 'B体育登录', 'FB体育', 'KB体育', 'bb贝博', 'bet体育', 'b体育app', 'b体育官方', 'b体育官网', 'yb体育', '爱游戏app', '爱游戏ayx',
           '贝博app', '贝博体育', 'OB体育', '乐鱼体育', 'TG纸飞机'],
    '色情': ['色情', '情色', '性爱', '裸聊', '成人视频', '成人小说',
           '约炮', '一夜情', '偷拍', '自拍', '夫妻交友', '国产黄色', '换妻', '小姐', '上门服务', '午夜无码', '大杳蕉', '无码久久', '色综合久久', 'Av麻豆', '国产麻豆', '在线av',
           '无码一区', '免费无码', '颜射', '黑丝诱惑', '第4色', '精品久久', '大尺度私拍', '无毛白虎', '直播做爱', '肉便器', '蚊香社', '亚洲无码', '人妻熟女'],
    '盗版': ['盗版', '破解版', '盗版资源', '枪版','生活影院','高清电影','在线手机免费播放',
           '电影下载', '免VIP', '蓝光破解', 'BT下载', '磁力链接', '网盘资源', '星空影院', '青苹果影院', '青苹果乐园影院', '秋葵视频', '芭乐视频', '青鸟影院', '四虎影院', '星辰影视',
           '星辰影院', '秋霞电影网', '草民影院', '光棍影院', '丝瓜直播app', '大色窝', '成人短视频app', '茄子视频app', '豆奶短视频', '香蕉91', '奇米影视', '策驰影院',
           '麻花影视']
}

# 需要跳过的文件扩展名（小写）
SKIP_EXTENSIONS = {
    # 静态资源
    'css', 'js', 'json', 'xml', 'csv',
    # 图片
    'jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg', 'ico', 'webp',
    # 文档
    'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx',
    # 压缩包
    'zip', 'rar', '7z', 'tar', 'gz',
    # 音视频
    'mp3', 'wav', 'mp4', 'avi', 'mov', 'flv'
}

USER_AGENTS = [
    # Chrome
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36",
    
    # Firefox
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
    
    # Safari
    "Mozilla/5.0 (iPhone; CPU iPhone OS 13_2_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.0.3 Mobile/15E148 Safari/604.1",
    
    # Edge
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36 Edg/91.0.864.59"
]

# 创建output目录
output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
os.makedirs(output_dir, exist_ok=True)

# 预编译正则表达式
BLACKLIST_REGEX = {
    category: re.compile('|'.join([rf'\b{re.escape(kw.lower())}\b' for kw in keywords]), re.IGNORECASE)
    for category, keywords in BLACKLIST.items()
}

# 死链状态码列表
DEAD_LINK_STATUS_CODES = {400, 403, 404, 500, 502, 503, 504}
# 死链重试次数
DEAD_LINK_RETRIES = 2


# ==================== 工具函数 ====================
def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def print_with_time(message):
    print(f"[{get_current_time()}] {message}")


def is_whitelist(url):
    extracted = tldextract.extract(url)
    domain_suffix = f"{extracted.domain}.{extracted.suffix}"
    # 检查完整域名是否在白名单中（包括子域名）
    full_domain = f"{extracted.subdomain}.{extracted.domain}.{extracted.suffix}".lstrip('.')
    return any(full_domain.endswith(f'.{d}') or full_domain == d for d in WHITELIST_DOMAINS)


def check_black_keywords(text):
    text = html.unescape(text)  # 解码 &#xxxx; 格式的内容
    found = {}
    text_lower = text.lower()
    for category, pattern in BLACKLIST_REGEX.items():
        matches = pattern.findall(text_lower)
        if matches:
            found[category] = list(set(matches))[:5]
    return found


def get_output_filename(url):
    """根据URL生成输出文件名"""
    extracted = tldextract.extract(url)
    domain = f"{extracted.domain}_{extracted.suffix}".replace('.', '_')
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # 修改为输出到output目录
    return os.path.join(output_dir, f"dark_links_{domain}_{timestamp}.txt")


def is_hidden(tag):
    """检测标签是否被 CSS 隐藏"""
    style = tag.get('style', '').lower().replace(' ', '')
    # 常见隐藏方式
    hidden_patterns = [
        'display:none',
        'visibility:hidden',
        'font-size:0',
        'line-height:0',
        'opacity:0',
        'position:absolute;left:-',  # 移出屏幕外
        'text-indent:-999',
        'width:0;height:0',
    ]
    return any(p in style for p in hidden_patterns)


# ==================== 通知功能 ====================
def send_email_alert(content, is_final_report=False):
    """发送邮件通知"""
    if not SMTP_USER or SMTP_USER == "your_email@qq.com":
        return

    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USER
        msg['To'] = RECEIVER_EMAIL
        
        if is_final_report:
            msg['Subject'] = Header(f"暗链扫描完成报告 - {get_current_time()}", 'utf-8')
            body = f"扫描完成报告\n时间: {get_current_time()}\n扫描结果:\n{content}"
        else:
            source_url = content['source_url']
            dark_url = content['dark_url']
            keywords = content['keywords']
            is_hidden_link = content.get('is_hidden', False)
            
            msg['Subject'] = Header(f"暗链警报 - 发现潜在恶意链接", 'utf-8')
            
            keyword_str = "\n".join([f"{k}: {','.join(v)}" for k, v in keywords.items()])
            hidden_str = "\n[⚠️ 检测到CSS隐藏属性]\n" if is_hidden_link else ""
            
            body = (f"暗链警报{hidden_str}\n"
                    f"时间: {get_current_time()}\n"
                    f"来源页面: {source_url}\n"
                    f"黑链地址: {dark_url}\n"
                    f"关键词检测:\n{keyword_str}")

        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        server = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT)
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, [RECEIVER_EMAIL], msg.as_string())
        server.quit()
        # print_with_time(f"邮件通知发送成功: {RECEIVER_EMAIL}")
    except Exception as e:
        print_with_time(f"邮件通知失败: {str(e)}")


def write_to_file(filename, source_url, dark_url, keywords, is_hidden_link=False):
    """记录到文件并发送通知"""
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(f"检测时间: {get_current_time()}\n")
        f.write(f"来源页面: {source_url}\n")
        f.write(f"黑链URL: {dark_url}\n")
        if is_hidden_link:
            f.write(f"检测到隐藏属性: 是 (通过CSS隐藏)\n")
        for cat, words in keywords.items():
            f.write(f"类型: {cat}\n关键词: {', '.join(words)}\n")
        f.write("\n" + "=" * 50 + "\n\n")
    
    alert_data = {
        'source_url': source_url, 
        'dark_url': dark_url, 
        'keywords': keywords,
        'is_hidden': is_hidden_link
    }
    send_email_alert(alert_data)


# ==================== 改进的fetch_url ====================
def fetch_url(url, headers=None, verify=False, retry_with_selenium=True, session=None):
    """增强版请求函数，支持死链检测和Session复用"""
    dead_link_reason = None
    
    # 优先使用 Session
    request_func = session.get if session else requests.get

    try:
        response = request_func(url, headers=headers, timeout=30, verify=verify)

        # 检查状态码
        if response.status_code in DEAD_LINK_STATUS_CODES:
            dead_link_reason = f"HTTP {response.status_code}"
            raise requests.exceptions.RequestException(dead_link_reason)

        return response

    except Exception as e:
        if retry_with_selenium:
            # 先记录原始错误
            dead_link_reason = str(e)

            # 尝试Selenium
            try:
                html_content = fetch_with_selenium(url)
                if html_content:
                    fake_response = requests.models.Response()
                    fake_response.status_code = 200
                    fake_response._content = html_content.encode('utf-8')
                    # 模拟必要的 headers
                    fake_response.headers['Content-Type'] = 'text/html'
                    return fake_response
                dead_link_reason = "Selenium获取失败"
            except Exception as selenium_error:
                dead_link_reason = f"Selenium错误: {str(selenium_error)}"

        # 返回统一错误对象
        error_response = requests.models.Response()
        error_response.status_code = 999  # 自定义错误码
        error_response.dead_link_reason = dead_link_reason
        return error_response


# ==================== 改进的process_dark_link ====================
def process_dark_link(source_url, dark_url, headers, output_file):
    """改进的暗链处理函数"""
    try:
        # 先尝试常规请求
        response = fetch_url(dark_url, headers)

        if not response:
            print_with_time(f"全部获取方式失败: {dark_url}")
            return 0

        if response.status_code == 200:
            found = check_black_keywords(response.text)
            if found:
                write_to_file(output_file, source_url, dark_url, found)
                return 1
    except Exception as e:
        print_with_time(f"暗链检测异常: {dark_url} - {str(e)}")
    return 0

def extract_urls_from_text(text):
    """用正则提取文本中的 URL"""
    return re.findall(r'https?://[^\s<>"\']+', text)


# 改进后的正则生成函数
def build_regex(keywords):
    pattern = '|'.join([rf'{re.escape(kw)}' for kw in keywords])  # 移除 \b
    return re.compile(pattern, re.IGNORECASE)


# 生成新的正则规则
BLACKLIST_REGEX = {
    category: build_regex(keywords)
    for category, keywords in BLACKLIST.items()
}


def should_skip_url(url):
    """判断URL是否应该跳过检测"""
    parsed = urlparse(url)

    # 检查扩展名
    path = parsed.path.lower()
    if any(path.endswith(f'.{ext}') for ext in SKIP_EXTENSIONS):
        return True

    # 检查常见静态资源路径
    if '/static/' in path or '/assets/' in path or '/uploads/' in path:
        return True

    return False


# ==================== Selenium配置 ====================
def init_selenium_driver():
    """初始化Selenium WebDriver（完整修复版）"""
    # 确保导入所需库
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service as ChromeService  # 新版本
        from selenium.webdriver.common.service import Service as LegacyService  # 旧版本
        from selenium.webdriver.chrome.options import Options
        from webdriver_manager.chrome import ChromeDriverManager
        import random
        # print(webdriver.__version__)
    except ImportError as e:
        raise ImportError(f"Required packages not found: {e}")

    # 检查全局 USER_AGENTS 是否存在
    if not globals().get('USER_AGENTS'):
        raise ValueError("USER_AGENTS list not defined in global scope")

    chrome_options = Options()
    
    # 基础反检测配置
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    
    # 反自动化检测配置
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # 随机选择User-Agent
    selected_ua = random.choice(USER_AGENTS)
    chrome_options.add_argument(f'user-agent={selected_ua}')
    
    try:

        # 自动管理ChromeDriver
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # 移除navigator.webdriver属性
        driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {"
            "get: () => undefined,"
            "enumerable: true"
            "})"
        )
        
        return driver
    except Exception as e:
        raise RuntimeError(f"Selenium初始化失败: {str(e)}")


def fetch_with_selenium(url, timeout=30):
    """使用Selenium获取页面（增加错误处理）"""
    try:
        driver = init_selenium_driver()
        driver.get(url)
        
        # 模拟人类操作
        time.sleep(random.uniform(1, 3))
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2)")
        time.sleep(random.uniform(0.5, 1.5))
        
        return driver.page_source
    except Exception as e:
        # print_with_time(f"Selenium获取失败: {str(e)}")
        return None
    finally:
        if 'driver' in locals():
            driver.quit()


def record_dead_link(filename, source_url, dead_url, reason, status_code=None):
    """记录死链到单独文件"""
    # 确保文件名也指向output目录
    if not filename.startswith(output_dir):
        filename = os.path.join(output_dir, os.path.basename(filename))

    with open(filename, 'a', encoding='utf-8') as f:
        f.write(f"检测时间: {get_current_time()}\n")
        f.write(f"来源页面: {source_url}\n")
        f.write(f"死链URL: {dead_url}\n")
        f.write(f"错误类型: {reason}\n")
        if status_code:
            f.write(f"状态码: {status_code}\n")
        f.write("\n" + "=" * 50 + "\n\n")

def process_link(source_url, target_url, headers, dark_file, dead_file, session=None, is_hidden_link=False):
    """处理链接（同时检测暗链和死链）"""
    try:
        response = fetch_url(target_url, headers, session=session)

        # === 死链检测 ===
        if response.status_code == 999:  # 我们的自定义错误码
            record_dead_link(
                dead_file,
                source_url,
                target_url,
                getattr(response, 'dead_link_reason', '未知错误'),
                getattr(response, 'status_code', None)
            )
            return (0, 1)  # (暗链计数, 死链计数)

        # === 暗链检测 ===
        if response.status_code == 200:
            found = check_black_keywords(response.text)
            if found:
                write_to_file(dark_file, source_url, target_url, found, is_hidden_link)
                hidden_tag = "[隐藏]" if is_hidden_link else ""
                print_with_time(f"发现{hidden_tag}暗链: {target_url} (来自 {source_url})")
                return (1, 0)  # 发现暗链

        return (0, 0)  # 正常链接
    except Exception as e:
        print_with_time(f"链接处理失败: {target_url} - {str(e)}")
        return (0, 0)

def scan_site(start_url, max_depth, workers, headers, global_processed):
    """扫描单个站点"""
    start_url = start_url.strip().lower()
    if not start_url.startswith(('http://', 'https://')):
        print_with_time(f'跳过非法URL: {start_url}')
        return

    # 新增死链文件初始化
    dead_links_file = os.path.join(output_dir, f"dead_links_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
    print_with_time(f"开始扫描站点: {start_url}")
    print_with_time(f"死链报告将保存至: {dead_links_file}")
    dead_link_count = 0

    extracted = tldextract.extract(start_url)
    main_domain = f"{extracted.domain}.{extracted.suffix}"
    output_file = get_output_filename(start_url)
    print_with_time(f"主域名: {main_domain}")
    print_with_time(f"结果将保存至: {output_file}")

    # 本地站内爬取去重
    visited = set()
    queue = deque([(start_url, 0)])
    dark_link_count = 0

    # 使用 Session 优化性能
    with requests.Session() as session:
        session.headers.update(headers)
        
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = []
            while queue or futures:
                # 非阻塞检查已完成的任务
                completed_futures = [f for f in futures if f.done()]
                for future in completed_futures:
                    try:
                        res = future.result()
                        if res:
                            dark_inc, dead_inc = res
                            dark_link_count += dark_inc
                            dead_link_count += dead_inc
                    except Exception as e:
                        print_with_time(f"任务处理异常: {str(e)}")
                    futures.remove(future)

                if not queue:
                    if futures:
                        time.sleep(0.5)
                        continue
                    else:
                        break

                current_url, depth = queue.popleft()
                if depth > max_depth or current_url in visited:
                    continue

                visited.add(current_url)
                print_with_time(f"扫描(深度{depth}): {current_url}")

                try:
                    response = fetch_url(current_url, headers, session=session)
                    if not response or 'text/html' not in response.headers.get('Content-Type', ''):
                        continue

                    soup = BeautifulSoup(response.text, 'lxml')
                    
                    # 1. 处理标签中的链接
                    tags = ['a', 'area', 'link']
                    elements = soup.find_all(tags, href=True)
                    for element in elements:
                        href = element.get('href', '').strip()
                        if not href: continue
                        
                        # 检测是否是隐藏链接
                        is_hidden_link = is_hidden(element)
                        
                        if not href.startswith(('http://', 'https://')):
                            if not href.startswith('/'): href = '/' + href
                        absolute_url = urljoin(current_url, href)

                        if should_skip_url(absolute_url):
                            continue

                        parsed = urlparse(absolute_url)
                        if parsed.scheme not in ('http', 'https'): continue

                        target_extracted = tldextract.extract(absolute_url)
                        target_domain = f"{target_extracted.domain}.{target_extracted.suffix}"

                        if is_whitelist(absolute_url):
                            continue
                        elif target_domain != main_domain:
                            # 全局去重检查（针对外链检测）
                            if absolute_url in global_processed:
                                continue
                            global_processed.add(absolute_url)
                            
                            future = executor.submit(
                                process_link, 
                                current_url, 
                                absolute_url, 
                                headers, 
                                output_file, 
                                dead_links_file,
                                session=session,
                                is_hidden_link=is_hidden_link
                            )
                            futures.append(future)
                        else:
                            # 同域名，继续爬取
                            if absolute_url not in visited:
                                queue.append((absolute_url, depth + 1))

                    # 2. 处理纯文本中的URL
                    text_elements = soup.find_all(string=True)
                    for text in text_elements:
                        # 文本中的URL无法直接通过父标签判断CSS隐藏，但可以检查其父标签
                        parent = text.parent
                        is_hidden_text = is_hidden(parent) if parent else False
                        
                        urls = extract_urls_from_text(text)
                        for href in urls:
                            absolute_url = href.strip()
                            if not absolute_url or should_skip_url(absolute_url):
                                continue

                            parsed = urlparse(absolute_url)
                            if parsed.scheme not in ('http', 'https'): continue

                            target_extracted = tldextract.extract(absolute_url)
                            target_domain = f"{target_extracted.domain}.{target_extracted.suffix}"

                            if is_whitelist(absolute_url):
                                continue
                            elif target_domain != main_domain:
                                if absolute_url in global_processed:
                                    continue
                                global_processed.add(absolute_url)

                                future = executor.submit(
                                    process_link, 
                                    current_url, 
                                    absolute_url, 
                                    headers, 
                                    output_file, 
                                    dead_links_file,
                                    session=session,
                                    is_hidden_link=is_hidden_text
                                )
                                futures.append(future)
                            else:
                                if absolute_url not in visited:
                                    queue.append((absolute_url, depth + 1))
                    
                    time.sleep(random.uniform(0.3, 0.8))

                except Exception as e:
                    print_with_time(f"页面处理异常: {current_url} - {str(e)}")


    # 扫描完成报告
    scan_result = (
        f"站点 {start_url} 扫描完成！\n"
        f"总扫描页面: {len(visited)}\n"
        f"发现暗链: {dark_link_count}\n"
        f"发现死链: {dead_link_count}\n"
        f"报告已保存至 output 目录"
    )
    print_with_time(scan_result)
    
    # 仅在发现暗链时发送完成报告邮件
    if dark_link_count > 0:
        send_email_alert(scan_result, is_final_report=True)
    else:
        print_with_time(f"站点 {start_url} 未发现暗链，静默结束。")


def main():
    # 参数解析
    parser = argparse.ArgumentParser(description='暗链检测工具')
    parser.add_argument('urls', nargs='*', help='起始URL列表，例如：https://url1 https://url2')
    parser.add_argument('--file', help='包含起始URL的文件，每行一个URL')
    parser.add_argument('--depth', type=int, default=5, help='最大爬取深度（默认5）')
    parser.add_argument('--workers', type=int, default=5, help='并发工作线程数（默认5）')
    args = parser.parse_args()

    # 初始化起始URL列表
    start_urls = args.urls if args.urls else []
    if args.file:
        if os.path.exists(args.file):
            with open(args.file, 'r', encoding='utf-8') as f:
                start_urls.extend([line.strip() for line in f if line.strip()])
        else:
            print_with_time(f"错误：文件 {args.file} 不存在")
            return

    if not start_urls:
        print_with_time("错误：请提供至少一个起始URL或使用 --file 参数")
        parser.print_help()
        return

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Connection': 'close'
    }

    print_with_time(f"共计待扫描站点: {len(start_urls)} 个")

    # 全局已处理URL集合，用于跨站点去重
    global_processed = set()

    for url in start_urls:
        try:
            scan_site(url, args.depth, args.workers, headers, global_processed)
        except Exception as e:
            print_with_time(f"站点 {url} 扫描过程中出现严重异常: {str(e)}")

    # 打开结果文件所在目录
    try:
        if os.name == 'nt':  # Windows
            os.startfile(output_dir)
        elif os.name == 'posix':  # macOS/Linux
            os.system(f'open "{output_dir}"')
    except:
        pass



if __name__ == "__main__":
    main()

python 01.py --file urls.txt --workers 10 --depth 2

nohup python3 01.py --file urls.txt --workers 15 --depth 2 &

linux需要下载Chrome

# 1. 更新系统包列表
sudo apt update

# 2. 安装必要的依赖项
sudo apt install -y libappindicator1 libindicator7 fonts-liberation libnss3 lsb-release xdg-utils

# 3. 下载最新的 Google Chrome 安装包
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb

# 4. 安装 Chrome
sudo apt install -y ./google-chrome-stable_current_amd64.deb

# 5. 验证安装是否成功
google-chrome --version

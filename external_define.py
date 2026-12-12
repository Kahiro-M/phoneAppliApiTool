
from pathlib import Path
import configparser

# ──────────────
# オプション定義
# ──────────────
# タイトル
PROGRAM_TITLE = 'PHONE APPLI PEAPLE APIツール v.1.0.1'

# 実行ファイル名
PROGRAM_FILE_NAME = 'urlReq'

# 説明文
ARG_DESCRIPTION = 'PHONE APPLI PEAPLE APIツールです。APIエンドポイントとトークンを指定して、社外連絡先または社内連絡先の情報を取得し、CSVファイルに出力します。'

# ファイル参照が必要なキーワード
CSV_FILE_KEYWORDS = ("csv","output",)
IMG_FILE_KEYWORDS = ("img", "image",)
TXT_FILE_KEYWORDS = ("txt", "text",)
DIR_FILE_KEYWORDS = ("dir", "directory",)
FILE_KEYWORDS = ("file",)+CSV_FILE_KEYWORDS+IMG_FILE_KEYWORDS+TXT_FILE_KEYWORDS+DIR_FILE_KEYWORDS

# 引数定義
OPTION_DEFS = [
    #    name           type       default                                   required        store_true        frame(GUI用)          width(GUI)  choices(GUI)                           help
    dict(name='url',    type=str,  default='https://api.phoneappli.net/v1/', required=True,  store_true=False, frame='API',          width=50,   choices=None,                          help='APIエンドポイント'),
    dict(name='token',  type=str,  default='XXXXXX...',                      required=True,  store_true=False, frame='API',          width=50,   choices=None,                          help='APIトークン'),
    dict(name='method', type=str,  default='社外連絡先',                     required=True,  store_true=False, frame='ファイル設定', width=None, choices=['社外連絡先','社内連絡先'],   help='APIメソッド'),
    dict(name='output', type=str,  default='output.csv',                     required=True,  store_true=False, frame='ファイル設定', width=None, choices=None,                          help='出力CSVファイルパス'),
    dict(name='enc',    type=str,  default='utf-8-sig',                      required=True,  store_true=False, frame='ファイル設定', width=None, choices=['CP932','utf-8','utf-8-sig'], help='文字エンコード'),
    dict(name='debug',  type=bool, default=False,                            required=False, store_true=True,  frame='その他',       width=None, choices=None,                          help='デバッグモード'),
]
CONFIG_DEFAULT = "config.ini"

# ──────────────
# iniファイルの読み書き関数
# ──────────────
# OPTION_DEFSの型定義に従ってiniファイルを読み込む
def load_ini(config_path: str) -> dict:
    config = configparser.ConfigParser()
    if not Path(config_path).exists():
        return {}

    config.read(config_path, encoding='utf-8')
    section = 'settings'
    if section not in config:
        return {}

    ini = config[section]
    result = {}

    for opt in OPTION_DEFS:
        key = opt['name']
        if key not in ini:
            continue
        if opt['type'] == int:
            result[key] = ini.getint(key)
        elif opt['type'] == bool or opt['store_true']:
            result[key] = ini.getboolean(key)
        else:
            result[key] = ini[key]

    return result

# 現在の設定値をiniとして書き出す
def save_ini(config_path: str, merged: dict) -> None:
    config = configparser.ConfigParser()
    config['settings'] = {}

    for opt in OPTION_DEFS:
        key = opt['name']
        value = merged.get(key)
        if value is None:
            config['settings'][key] = ''
        else:
            config['settings'][key] = str(value).lower() if isinstance(value, bool) else str(value)

    with open(config_path, 'w', encoding='utf-8') as f:
        config.write(f)

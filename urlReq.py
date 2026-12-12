import os
from pathlib import Path
import argparse
import sys
from file_size import get_file_size_str,get_file_size
from mkdir_datetime import mkdir_dt,get_today_date,get_now_time

import json
import csv
import requests

# 標準出力をUTF-8に再設定（Windows環境での文字化け対策）
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# stdout をファイルと元のストリームに同時に書き出すラッパー
class _Tee:
    def __init__(self, stream, filepath: str):
        # 元ストリームを行バッファリングに設定してからラップ
        if hasattr(stream, 'reconfigure'):
            # バイナリモード（rb/wb/ab）でなければ行バッファリングを設定
            mode = getattr(stream, 'mode', 'w')
            if mode not in ('rb', 'wb', 'ab'):
                try:
                    stream.reconfigure(line_buffering=True)
                except Exception:
                    pass
        self._stream = stream
        self._file = open(filepath, "w", encoding="utf-8", buffering=1)

    def write(self, data):
        self._stream.write(data)
        self._file.write(data)

    def flush(self):
        self._stream.flush()
        self._file.flush()

    def close(self):
        self._file.close()

    # sys.stdout が持つ属性に委譲（subprocess等の互換性のため）
    def __getattr__(self, name):
        return getattr(self._stream, name)
    
# ──────────────────────────────────────────
# 実行
# ──────────────────────────────────────────

# JSON内から、辞書のリストを探す
def find_record_sets(value, path="$"):
    found = []

    if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
        found.append((path, value))

    if isinstance(value, dict):
        for key, child in value.items():
            found.extend(find_record_sets(child, f"{path}.{key}"))

    elif isinstance(value, list):
        for i, child in enumerate(value):
            found.extend(find_record_sets(child, f"{path}[{i}]"))

    return found

# data.contacts のようなドット区切りの場所から値を取り出す
def get_by_path(value, path):
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            raise ValueError(f"指定された場所がJSON内にありません: {path}")
        value = value[part]
    return value

# 入れ子のオブジェクトを company.name のような列名に展開
def flatten(value, prefix=""):
    result = {}

    if isinstance(value, dict):
        for key, child in value.items():
            column = f"{prefix}.{key}" if prefix else str(key)
            result.update(flatten(child, column))

    elif isinstance(value, list):
        for index, child in enumerate(value):
            column = f"{prefix}.{index}" if prefix else str(index)
            result.update(flatten(child, column))

    else:
        # CSVに出せる値はそのまま保持する
        result[prefix] = value

    return result

def main():
    args = do_arg_parse()
    do(args)

def do(args):    
    dbg_dir_path = None
    
    # デバッグモードの場合、標準出力をファイルにも保存するためのクラス
    if args['debug']:
        import sys
        dbg_dir_path = Path(mkdir_dt())  # デバッグ用にフォルダ作成
        log_path = dbg_dir_path / (Path(args['output']).stem + "_debug.log")
        _tee = _Tee(sys.stdout, log_path)  # reconfigure もここで完結
        sys.stdout = _tee
        print(f'デバッグモードが有効です。 {dbg_dir_path} に保存されます。', flush=True)

    print(f'====== {PROGRAM_TITLE} ======', flush=True)
    print('                  v.0.0.1', flush=True)
    print(f'指定された引数: {args}', flush=True)
    print('実行日時: ' + get_today_date() + ' ' + get_now_time(), flush=True)
    print('ファイル存在チェック:', flush=True)
    for key, value in args.items():
        if isinstance(value, str) and value.endswith(('.csv', '.CSV')):
            if not os.path.exists(value):
                print(f'  - {key}: {value} が存在しません', flush=True)
            else:
                print(f'  - {key}: {value} が存在します', flush=True)
                print(f'    ファイルサイズ(KB): {get_file_size(value)}', flush=True)
                print(f'    ファイルサイズ(文字列): {get_file_size_str(value)}', flush=True)

    if args['debug']:
        print('--- デバッグモード', flush=True)
        print(f'   - args : {args}', flush=True)
        print(f'   - dbg_dir_path : {dbg_dir_path}', flush=True)
        save_ini(dbg_dir_path / 'config.ini', args)  # デバッグ用に現在の設定値をiniとして保存
        for i, (key, value) in enumerate(args.items()):
            print(f'      {i:03} {key}:{value}',flush=True)
            if isinstance(value, str) and value.endswith(('.csv', '.CSV')):
                if os.path.exists(value):
                    # デバッグ用にファイルをコピー
                    import shutil
                    dest_path = dbg_dir_path / os.path.basename(value)
                    shutil.copy2(value, dest_path)
                    print(f'  - {key}: {value} を {dest_path} にコピーしました。', flush=True)

    headers = {
        "X-Pa-Api-Key": args['token'],
    }

    param = {}

    url = args['url']
    if args['method'] == '社外連絡先':
        headers["Accept"] = "application/json"
        url += 'externalContacts'
        param['page'] = 0
        param['select'] = "contactId,folderId,companyName,companyNameKana,companyDelegatedPhoneNum,companyUrl,headquartersLocation,divisionName,divisionNameKana,divisionDelegatedPhoneNum,divisionUrl,officeLocation,position,fullname,fullnameKana,fullnameAlphabet,phoneNum,companyMobileNum,personalMobileNum,mobileNum,faxNum,email1,email2,webUrl,comment,remarks,ocrStatus,ocrType,ocrResult,bizcardExchangeAttendees,bizcardExchangeDate,contactDetailsUrl,registeredUser,registeredAt,updatedAt"
    elif args['method'] == '社内連絡先':
        headers["Accept"] = "application/json"
        url += 'users'
        param['page'] = 0
        param['select'] = "userId,loginId,employeeNum,divisions,positionsOfDivision,position,positionAlphabet,post,fullname,fullnameKana,fullnameAlphabet,extensionNum,phoneNum,companyMobileNum,personalMobileNum,mobileNum,faxNum,email1,email2,sortScore,collaborations,comment,remarks,skill,initialPasswordForceChange,userType,roles,paapiAvailable,enabled,forceRequestOperator,gotalkAvailable,gotalkLogDownloadAvailable,forceLocalAuthentication,pbxFeatureAvailable,thanksAvailable,androidSmsAvailable,pbxPartition,webUrl,level,pcMacAddress,mobileMacAddress,bleId,deviceIdAcceptInitialize,deviceId,groupware,m365Account,gwsAccount,pbxAccount,iosPasyncLabel,ctiPort,incomingPopupIosApns,tenantCucmAdapterSettings,tenantAvayaAdapterSettings,anpiLoginId,spCallSettings,officeLinkExtensionNum,officeLinkCallSettings,contactDetailsUrl"
    else:
        print(f"---ERROR", flush=True)
        print(f"   指定された method が不正です: {args['method']}", flush=True)
        raise ValueError(f"指定された method が不正です: {args['method']}")

    hasMore = True
    all_records = []
    while hasMore:
        response = requests.get(url, headers=headers, params=param, timeout=300)
        # HTTPエラーなら、JSON解析より先に検出
        if not response.ok:
            if hasattr(response, "json"): 
                detail = f"詳細={response.json()!r}"
            else:
                detail = ""
            print(f"---ERROR", flush=True)
            print(f"   APIエラー: HTTP {response.status_code}; ",flush=True)
            print(f"   理由={response.reason!r}",flush=True)
            print(f"   {detail}",flush=True)
            raise RuntimeError(
                f"APIエラー: HTTP {response.status_code}; "
            )
        if not response.content.strip():
            print(f"---ERROR", flush=True)
            print(f"   レスポンスが空です: HTTP {response.status_code}", flush=True)
            raise RuntimeError(
                f"レスポンスが空です: HTTP {response.status_code}"
            )
        try:
            records = response.json()
            hasMore = records.get('hasMore', False)
            all_records.extend(records.get('items', []))
            param['page'] += 1
        except requests.exceptions.RequestException as e:
            print(f"---ERROR", flush=True)
            print(f"   リクエストエラー: {e}", flush=True)
            raise RuntimeError(f"リクエストエラー: {e}")


    # 入れ子のオブジェクトを company.name のような列名に展開
    rows = [flatten(record) for record in all_records]

    # 全レコードのキーを集めて列にする。途中のレコードにしかないキーも含む。
    columns = list(dict.fromkeys(key for row in rows for key in row))

    output = sys.stdout if args['output'] == "-" else open(
        args['output'], "w", encoding=args['enc'], newline=""
    )
    try:
        writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    finally:
        if output is not sys.stdout:
            output.close()
    return 'end'

# 相対パス取得
def get_relative_path(filePath):
    from pathlib import Path
    if(Path(filePath).is_absolute()):
        return Path(filePath).relative_to(Path.cwd())
    else:
        return filePath

# 絶対パス取得
def get_absolute_path(filePath):
    from pathlib import Path
    if(Path(filePath).is_absolute()):
        return filePath
    else:
        return Path(filePath).resolve()

# 引数解析
def do_arg_parse() -> dict:
    parser = build_parser(ARG_DESCRIPTION)
    args = parser.parse_args()
    arg_dict = vars(args)
    config_path = arg_dict.pop('config')
    ini_dict = load_ini(config_path)

    # 優先順位: 引数 > ini > デフォルト
    merged = {}
    for opt in OPTION_DEFS:
        key = opt['name']
        if arg_dict.get(key) is not None:
            merged[key] = arg_dict[key]
        elif key in ini_dict:
            merged[key] = ini_dict[key]
        else:
            merged[key] = opt['default']

    # 必須チェック
    for opt in OPTION_DEFS:
        if opt['required'] and not merged.get(opt['name']):
            parser.error(f'--{opt["name"]} が指定されていません（引数またはiniファイルで設定してください）')

    # iniファイルが存在しない場合は現在の設定値で生成する
    if Path(config_path).exists()==False:
        save_ini(config_path, merged)

    return merged


# ──────────────
# オプション定義
# ──────────────
from external_define import OPTION_DEFS, ARG_DESCRIPTION, CONFIG_DEFAULT, PROGRAM_TITLE

# ──────────────
# INIファイルの読み書き関数
# ──────────────
from external_define import load_ini, save_ini

# OPTION_DEFSからargparseを生成
def build_parser(desc=ARG_DESCRIPTION) -> argparse.ArgumentParser:
    import argparse
    parser = argparse.ArgumentParser(description=desc)
    parser.add_argument('--config', default=CONFIG_DEFAULT, help='設定ファイルパス')

    for opt in OPTION_DEFS:
        if opt['store_true']:
            parser.add_argument(f'--{opt["name"]}', action=argparse.BooleanOptionalAction, default=None, help=opt['help'])
        else:
            parser.add_argument(f'--{opt["name"]}', type=opt['type'], default=None, help=opt['help'])

    return parser


if __name__ == '__main__':
    if getattr(sys, "frozen", False):
        # PyInstallerでexe化した場合
        app_dir = Path(sys.executable).resolve().parent
    else:
        # Pythonスクリプトとして実行した場合
        app_dir = Path(__file__).resolve().parent

    os.chdir(app_dir)
    print("作業フォルダー:", Path.cwd())

    main()
pyinstaller --onefile --icon=icon.ico urlReq.py -n urlReq

pyinstaller --onefile --noconsole ^
--name urlReq_gui ^
--add-data "external_define.py;." ^
--add-data "mkdir_datetime.py;." ^
--add-data "urlReq.py;." ^
--add-data "file_size.py;." ^
--add-data "icon.ico;." ^
--icon=icon.ico urlReq_gui.py 
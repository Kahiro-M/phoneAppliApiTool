pyinstaller --onefile --icon=icon.ico sample.py -n sample

pyinstaller --onefile --noconsole ^
--name sample_gui ^
--add-data "external_define.py;." ^
--add-data "mkdir_datetime.py;." ^
--add-data "sample.py;." ^
--add-data "file_size.py;." ^
--add-data "icon.ico;." ^
--icon=icon.ico sample_gui.py 
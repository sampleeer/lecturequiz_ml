from pathlib import Path
import zipfile,shutil,time
name='lecture_v5_compare.zip'
source=Path.home()/'Downloads'/name
for _ in range(50):
    if source.is_file() and zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z,zipfile.ZipFile('lecture_v5.zip') as before:
            assert z.testzip() is None
            assert z.read('generation5.json')==before.read('generation5.json')
        if not Path(name).exists():shutil.copyfile(source,name)
        print('Downloaded',source.stat().st_size)
        break
    time.sleep(2)
else:raise TimeoutError()

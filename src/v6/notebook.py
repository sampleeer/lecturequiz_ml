from sources import *
def build():
    s=Path('judge.py').read_text()
    p=s[s.index('def prompt('):s.index('def batch(')]
    code=Path('experiment.py').read_text().replace('from judge import prompt',p)
    inputs=load('slides.json')
    assert all(set(r)==set('id lecture topic page quote'.split()) for r in inputs)
    cells=[]
    for i,body in enumerate(['# LectureQuiz v6 · E1–E6\nЭксперимент на 30 фрагментах. Включите GPU и выполните все ячейки. E1–E4 показывают число разобранных заданий, E5–E6 показывают прохождение фильтра. Качество оценивается отдельно.','%pip -q install transformers==4.57.3 accelerate==1.10.1 bitsandbytes==0.48.2',code+'\nslides='+repr(inputs),Path('gpu.py').read_text()]):
        if i>=2:compile(body,'cell','exec')
        c=dict(cell_type='code' if i else 'markdown',metadata={},id='quiz6-'+str(i),source=body.splitlines(True))
        if i:c.update(outputs=[],execution_count=None)
        cells.append(c)
    return dict(cells=cells,metadata=dict(accelerator='GPU',kernelspec=dict(name='python3',display_name='Python 3',language='python')),nbformat=4,nbformat_minor=5)
if __name__=='__main__':dump('LectureQuiz_v6.ipynb',build())

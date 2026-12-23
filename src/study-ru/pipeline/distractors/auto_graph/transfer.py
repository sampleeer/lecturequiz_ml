from extract import *
sys.path.insert(0,str(D.parent))
import experiment
def transfer():
    quotes=read(D/'quotes.json')
    return {i:dict(q=q,answer=a,quote=quotes[i]) for i,a,q in
      (s.split('\t') for s in (D/'transfer.tsv').read_text().splitlines())}
def main(replay):
    llm=engine(replay)
    for m,n in [('E0',110),('E1',265),('E3',205)]:
        raw=llm.run('transfer-'+m,{i:experiment.prompt(x,m) for i,x in transfer().items()},limit=n)
        write(R/(m+'.json'),raw)
if __name__=='__main__':main('--replay' in sys.argv)

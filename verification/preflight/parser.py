def parse(s):
 st=[]; a=None
 for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s):
  if t=='(': 
   b=[]
   if st:st[-1].append(b)
   st.append(b);a=b
  elif t==')':a=st.pop()
  else:st[-1].append(json.loads(t) if t.startswith('"') else t)
 return a
def sub(a,k):return [x for x in a if isinstance(x,list) and x[0]==k]
def get(a,k):return next(iter(sub(a,k)),[])
def spin(x,y,d):t=math.radians(d);return x*math.cos(t)-y*math.sin(t),x*math.sin(t)+y*math.cos(t)

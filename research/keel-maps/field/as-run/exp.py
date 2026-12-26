import re,subprocess
for _ in range(40):
    o=subprocess.run(['bash','/tmp/tc.sh'],capture_output=True,text=True).stdout
    m=set(re.findall(r"error\[CAP-PRIVATE\]: (?:\w+ )*'(\w+)' is private to (\S+?);",o))
    if not m: break
    for n,f in m:
        f='/home/claude/saddle/'+f; t=open(f).read(); t2=re.sub(r"(?m)(^|; |\} )((?:const )?(?:int|void|string|bool|List<int>) "+n+r"\b(?= =|\())",r"\1export \2",t,count=1); assert t2!=t,n; open(f,'w').write(t2)
print('\n'.join(l for l in o.split('\n') if re.search('FAIL|PASS|rror|Romani|Gaza|Jerusalem|as it',l))[:3500])

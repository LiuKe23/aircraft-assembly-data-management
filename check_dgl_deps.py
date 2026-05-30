import sys
print(sys.executable)
mods=['streamlit','neo4j','pandas','requests','mysql.connector','minio']
for m in mods:
    try:
        __import__(m)
        print(m,'OK')
    except Exception as e:
        print(m,'NO',type(e).__name__,e)

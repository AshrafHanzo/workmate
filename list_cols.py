import psycopg2
c=psycopg2.connect(host='103.14.123.44',port=5432,database='mydb',user='sql_developer',password='Dev@123').cursor()
c.execute("SELECT column_name FROM information_schema.columns WHERE table_name='automation_logs' ORDER BY ordinal_position")
for r in c.fetchall():
    print(r[0])

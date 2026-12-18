import csv
rows=list(csv.DictReader(open('data/raw_survey.csv')))
print(sum(r['answer']=='yes' for r in rows)/len(rows))

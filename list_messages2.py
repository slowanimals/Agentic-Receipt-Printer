import ezgmail as eg
import datetime as dt


eg.init(credentialsFile="json_files/school_credentials.json", tokenFile="json_files/school_token_file.json")

results = eg.search(f'newer_than:1d')
for i in results:
    print(f'{(i.senders(), i.text)}\n=====\n')
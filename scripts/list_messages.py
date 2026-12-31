import ezgmail as eg

eg.init(credentialsFile="json_files/school_credentials.json", tokenFile="json_files/school_token_file.json")

results = eg.search(f'newer_than:1d')
print((results[-1].senders()[-1]).split(' <')[0])
# for i in results:
#     # print(f'{(i.senders(), i.text)}\n=====\n')
#     print(eg.summary(i))
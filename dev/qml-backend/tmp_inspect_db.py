from pymongo import MongoClient
from bson import json_util
import json

c = MongoClient('mongodb://localhost:27017')
db = c['qml_simulator']
print('jobs count:', db.jobs.count_documents({}))
print('training_results count:', db.training_results.count_documents({}))
for doc in db.training_results.find().limit(5):
    print(json.dumps(doc, default=json_util.default))

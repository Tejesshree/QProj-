from pymongo import MongoClient

c = MongoClient('mongodb://localhost:27017')
db = c['qml_simulator']

print('Before: jobs indexes:')
for idx in db.jobs.list_indexes():
    print(idx)

# Drop legacy index if present
try:
    idx_names = [i['name'] for i in db.jobs.list_indexes()]
    if 'job_id_1' in idx_names:
        print('Dropping index job_id_1 from jobs')
        db.jobs.drop_index('job_id_1')
    else:
        print('No job_id_1 index present on jobs')
except Exception as e:
    print('Error while checking/dropping jobs index:', e)

# Remove documents containing a separate job_id field that is null
try:
    res = db.jobs.delete_many({'job_id': None})
    print('Deleted jobs documents with job_id == None:', res.deleted_count)
except Exception as e:
    print('Error deleting null job_id jobs docs:', e)

print('After: jobs indexes:')
for idx in db.jobs.list_indexes():
    print(idx)

print('Done')

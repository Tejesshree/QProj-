from pymongo import MongoClient

c = MongoClient('mongodb://localhost:27017')
db = c['qml_simulator']

print('Before: training_results indexes:')
for idx in db.training_results.list_indexes():
    print(idx)

# Drop legacy index if present
try:
    idx_names = [i['name'] for i in db.training_results.list_indexes()]
    if 'job_id_1' in idx_names:
        print('Dropping index job_id_1 from training_results')
        db.training_results.drop_index('job_id_1')
    else:
        print('No job_id_1 index present')
except Exception as e:
    print('Error while checking/dropping index:', e)

# Remove documents containing a separate job_id field that is null
try:
    res = db.training_results.delete_many({'job_id': None})
    print('Deleted documents with job_id == None:', res.deleted_count)
except Exception as e:
    print('Error deleting null job_id docs:', e)

# Also remove such fields from jobs collection just in case
try:
    res = db.jobs.delete_many({'job_id': None})
    print('Deleted jobs docs with job_id == None:', res.deleted_count)
except Exception as e:
    print('Error deleting null job_id jobs docs:', e)

print('After: training_results indexes:')
for idx in db.training_results.list_indexes():
    print(idx)

print('Done')

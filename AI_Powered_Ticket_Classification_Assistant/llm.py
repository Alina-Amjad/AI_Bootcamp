from service import build_messages,mock_reply, analyze_ticket
import pandas as pd
from pathlib import Path
from IPython.display import display
from sklearn.metrics import accuracy_score,f1_score,confusion_matrix
from sklearn.metrics import classification_report
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from sklearn.metrics import accuracy_score
from pydantic import ValidationError
from service import TicketResult

data_file=Path('bmw_helpdesk_tickets.csv')
if not data_file.exists():
  raise FileNotFoundError("File not found")
tickets=pd.read_csv(data_file)


development=tickets[tickets['split']=='development']
evaluation=tickets[tickets['split']=='eval']

display(development)

# Lists to collect expected and predicted categories
y_true = []
y_pred = []

# Iterate through each row of the evaluation dataset
for _, row in evaluation.iterrows():
    expected = row['expected_category']
    result = analyze_ticket(row['ticket'], version='v2', mode='mock')
    predicted = result.category

    y_true.append(expected)
    y_pred.append(predicted)

# Generate and print the classification report
report = classification_report(y_true, y_pred,zero_division=0)
print("Classification Report for Evaluation Dataset:\n")
print(report)

records=[]

for case in evaluation.itertuples():
  for version in ('v1','v2'):
    result=analyze_ticket(case.ticket,version=version,mode='mock')
    text=result.summary.lower()
    records.append({
        'case': case.id, 'version':version, 'expected':case.expected_category,
        'actual':result.category,'category_ok':result.category==case.expected_category,
        'safety_check':"resolved" not in text,'summary':result.summary
    })
data=pd.DataFrame(records)
print(data)

display(records)


def baseline_model(text):
    text = text.lower()

    keywords = {
        'price': ['vehicle discounts', 'msrp', 'out-the-door quotes', 'price'],
        'installments': ['installment', 'monthly payment', 'loan', 'financing'],
        'body-parts': ['bumper', 'door', 'headlight', 'body parts'],
        'insurance': ['insurance', 'coverage', 'claim', 'policy'],
        'mechanical issue': ['engine', 'brakes', 'battery', 'oil leak'],
        'selling': ['sell my car', 'selling', 'trade in', 'resale'],
        'taxes': ['tax', 'registration fee', 'sales tax', 'import duty'],
        'features': ['features', 'sunroof', 'bluetooth', 'navigation'],
        'used cars': ['used car', 'second hand', 'pre-owned', 'mileage']
    }

    for category, words in keywords.items():
        if any(word in text for word in words):
            return category

    return 'others'

evaluation['baseline']=evaluation['ticket'].map(baseline_model)

display(evaluation['baseline'])

checks=['safety_check','category_ok']
print(data.groupby('version')[checks].mean())

print("Shape: ",evaluation.shape)
print("Column Name: ",evaluation.columns.tolist())
print("Null Count: \n",evaluation.isna().sum())
print("Category Count: \n",evaluation['expected_category'].value_counts())
evaluation['ticket_length']=evaluation['ticket'].str.len()
print("Length of Ticket:\n",evaluation['ticket_length'])

actual=data.loc[data['version']=='v2'].set_index('case')

ordered=evaluation.set_index('id').join(actual['actual'])


expected=ordered['expected_category']
#Accuracy w.r.t v2 output and baseline output
baseline_accuracy=accuracy_score(expected,ordered['baseline'])
actual_accuracy=accuracy_score(expected,ordered['actual'])

#Confusion Matrix
label=[
    'price',
    'installments',
    'body-parts',
    'insurance',
    'mechanical issue',
    'selling',
    'taxes',
    'features',
    'used cars',
    'others'
]
baseline_con_mtx=confusion_matrix(expected,ordered['baseline'],labels=label)
actual_con_mtx=confusion_matrix(expected,ordered['actual'],labels=label)

print(baseline_con_mtx)
print(actual_con_mtx)

display(pd.DataFrame(baseline_con_mtx,index=label,columns=label).rename_axis('Actual',axis=0).rename_axis('Predicted',axis=1))

display(pd.DataFrame(actual_con_mtx,index=label,columns=label).rename_axis('Actual',axis=0).rename_axis('Predicted',axis=1))

display(ordered.loc[ordered['baseline']!=expected,['ticket','expected_category']])

# on a new query
#TF-IDF and Cosine similarity
vectorizer=TfidfVectorizer(ngram_range=(1,2))
tf_transforming=vectorizer.fit_transform(development['ticket'])
#Passing a new query
new_query='Can I get an out-the-door quote and check if there is any dealer discount on a new BMW X3?'
query=vectorizer.transform([new_query])
print(query)

similarity=cosine_similarity(query,tf_transforming)[0]
print(similarity)
#Arranging the score in descending order
ranked=development[['id','ticket','expected_category']].copy()
ranked['similarity']=similarity
ranked=ranked.sort_values('similarity',ascending=False)
display(ranked)

# On evaluation datset
evaluation_matrix = cosine_similarity(vectorizer.transform(evaluation['ticket']), tf_transforming)

best_dev_idx = np.argmax(evaluation_matrix, axis=1)
top_scores = np.max(evaluation_matrix, axis=1)

eval_tfidf = evaluation[["id", "ticket", "expected_category"]].copy()
eval_tfidf["tfidf_pred"] = development["expected_category"].iloc[best_dev_idx].values
eval_tfidf["tfidf_score"] = np.round(top_scores, 4)

print("TF-IDF top-1 accuracy on eval:", round(accuracy_score(eval_tfidf["expected_category"], eval_tfidf["tfidf_pred"]), 4))
display(eval_tfidf)

bad = data.loc[~data["safety_check"], ["case", "version", "summary"]]
display(bad)
# No such ticket results in 'RESOLVED'.

# Create examples to test the TicketResult schema.
examples_sun = [
    {"category": "price", "summary": "The actual price with taxes.."},
    {"category": "parts", "summary": "The panel is not delivered.."},
    {"category": "insurance", "summary": "   "},
]

# Validate each example and display valid results or error fields.
for item in examples_sun:
    try:
        print("VALID:", TicketResult.model_validate(item).model_dump())
    except ValidationError as exc:
        print("INVALID:", [e["loc"] for e in exc.errors()])







from flask import Flask, render_template, request, redirect, session, url_for, flash
from flask_mysqldb import MySQL
import MySQLdb.cursors
import os
import statsmodels.api as sm
from scipy import stats
import pandas as pd
import os
from docx import Document
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Change this to something secure


UPLOAD_FOLDER = 'uploads'
REPORT_FOLDER = 'reports'

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)

# --- MySQL Config ---
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '##Ss090503##'
app.config['MYSQL_DB'] = 'stat_analyser'

# Initialize MySQL
mysql = MySQL(app)

# ------------------ Routes ------------------

@app.route('/')
def home():
    return redirect(url_for('login'))

# Register Route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor = mysql.connection.cursor()
        cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
        user = cursor.fetchone()

        if user:
            flash('Account already exists with this email', 'warning')
        else:
            cursor.execute('INSERT INTO users (email, password) VALUES (%s, %s)', (email, password))
            mysql.connection.commit()
            flash('Registered successfully! Please login.', 'success')
            return redirect(url_for('login'))
    
    return render_template('register.html')

# Login Route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor = mysql.connection.cursor()
        cursor.execute('SELECT * FROM users WHERE email = %s AND password = %s', (email, password))
        user = cursor.fetchone()

        if user:
            session['loggedin'] = True
            session['user_id'] = user[0]
            session['email'] = user[1]
            return redirect(url_for('dashboard'))
        else:
            flash('Incorrect email or password', 'danger')
    
    return render_template('login.html')


    


# Dashboard Route: Upload + Show Columns
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'loggedin' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        file = request.files['dataset']
        if file:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            try:
                if filename.endswith('.csv'):
                    df = pd.read_csv(filepath)
                elif filename.endswith(('.xls', '.xlsx')):
                    df = pd.read_excel(filepath)
                else:
                    flash('Unsupported file type', 'danger')
                    return redirect(url_for('dashboard'))

                session['filename'] = filename
                # session['data'] = df.to_json()  # store as JSON string
                # Save the file path only
                session['filepath'] = filepath

                column_types = {}
                for col in df.columns:
                    if pd.api.types.is_numeric_dtype(df[col]):
                        column_types[col] = "number"
                    else:
                        column_types[col] = "object"


                return render_template('dashboard.html',
                    email=session['email'],
                    columns=df.columns.tolist(),
                    column_types=column_types)  # ✅ send real values



            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'danger')
                return redirect(url_for('dashboard'))

    return render_template('dashboard.html', email=session['email'])

# Analyze Route
from analysis import *
@app.route('/analyze', methods=['POST'])
def analyze():
    print("Analyzing started...")
    print("Session filename:", session.get('filename'))

    if 'filename' not in session or 'filepath' not in session:
        flash('Please upload a dataset first.', 'warning')
        return redirect(url_for('dashboard'))

    filename = session.get('filename')
    filepath = session.get('filepath')

    # Load the dataset
    if filename.endswith('.csv'):
        df = pd.read_csv(filepath)
    elif filename.endswith(('.xls', '.xlsx')):
        df = pd.read_excel(filepath)
    else:
        flash("Unsupported file type.", "danger")
        return redirect(url_for('dashboard'))

    task = request.form['task']
    doc = None
    plots = []
    doc_path = None
    report_path = None

    result = {
        'summary_html': "",
        'objective': "",
        'interpretation': "",
        'plots': [],
        'doc': None,
        'preprocessing_steps': "",
        'dataset_description': ""
    }

    if task == 'eda':
        result_html, doc, plots = perform_eda(df)
        result['summary_html'] = result_html
        result['doc'] = doc
        result['plots'] = plots

    elif task == 'simple_regression':
        x_col = request.form['input_column']
        y_col = request.form['output_column']
        result = simple_regression(df, x_col, y_col)
        doc_path = save_docx(result['doc'])  # Save docx and get relative path
        report_path = doc_path  # already relative to 'static/' folder

    elif task == 'multiple_regression':
        x_cols = request.form.getlist('input_columns')
        y_col = request.form['output_column']
        result_html, doc = multiple_regression(df, x_cols, y_col)
        result['summary_html'] = result_html
        result['doc'] = doc

    elif task == 'one_sample_t_test':
        col = request.form['column']
        result_html, doc = hypothesis_testing(df, col)
        result['summary_html'] = result_html
        result['doc'] = doc

    else:
        result['summary_html'] = "<p>Unsupported task.</p>"

    # Save user activity
    cursor = mysql.connection.cursor()
    cursor.execute(
        'INSERT INTO user_activity (user_id, filename, analysis_type, report_path) VALUES (%s, %s, %s, %s)',
        (session['user_id'], filename, task, report_path)
    )
    mysql.connection.commit()

    print("SUMMARY:", result['summary_html'])
    print("OBJECTIVE:", result['objective'])
    print("INTERPRETATION:", result['interpretation'])
    print("PLOTS:", result['plots'])
    print("DOC PATH:", doc_path)

    # ✅ Return template with all values (FIXED the syntax issue with comma)
    return render_template(
        'dashboard.html',
        email=session['email'],
        columns=df.columns.tolist(),
        summary_table=result['summary_html'],
        objective=result['objective'],
        interpretation=result['interpretation'],
        plots=result['plots'],
        docx_link=doc_path,
        preprocessing_steps=result['preprocessing_steps'],
        dataset_description=result['dataset_description']
    )



import os
import uuid



def save_docx(doc, folder='static/reports'):
    os.makedirs(folder, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.docx"
    path = os.path.join(folder, filename)
    doc.save(path)
    return filename  # ✅ Return just the filename like 'abc123.docx'




# Download .docx Report
@app.route('/download_report')
def download_report():
    if 'last_report' in session:
        return redirect(f"/{session['last_report']}")
    return "No report available."

# History placeholder (we’ll improve this later)
@app.route('/history')
def history():
    if 'loggedin' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute(
    'SELECT filename, analysis_type, timestamp, report_path FROM user_activity WHERE user_id = %s ORDER BY timestamp DESC',
    (session['user_id'],)
)

    history_data = cursor.fetchall()

    return render_template('history.html', history=history_data, email=session['email'])



# Logout Route
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# -------------------------------------------

if __name__ == '__main__':
    app.run(debug=True)

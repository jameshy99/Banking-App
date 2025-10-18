import random
import secrets
from flask import Flask, request, render_template, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash #Imports all the flask functions needed as well as SQLAlchemy and werkzeug for password security

#James Hylands
#Student number:w24017966

app = Flask(__name__)
app.secret_key = "secretKey"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///Accounts.db' #creates the database file that stores accounts, bank accounts and payees
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class BankAccount(db.Model): #initialises bank accounts
    id = db.Column(db.Integer, primary_key=True)
    balance = db.Column(db.Float, default=0.0, nullable=False)
    account_id = db.Column(db.Integer, db.ForeignKey('account.id'), nullable=False)
    account = db.relationship('Account', back_populates='bank_account')

class Account(db.Model): #initialises accounts
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    sortCode = db.Column(db.String(100), unique = True, nullable=False)
    accountNumber = db.Column(db.String(100), unique=True, nullable=False)
    bank_account = db.relationship('BankAccount', uselist=False, back_populates='account')

class Payee(db.Model): #initialises payees
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    accountnumber = db.Column(db.String(100), nullable=False)
    sortcode = db.Column(db.String(100), nullable=False)

def generateAN(): #generates a unique account number
        while True:
            accountNumber = str(random.randint(10000000, 99999999))
            if not Account.query.filter_by(accountNumber=accountNumber).first():
                return accountNumber
def generateSC(): # Generates a unique sort code
    while True:
        sortCode = str(random.randint(100000, 999999))
        if not Account.query.filter_by(sortCode=sortCode).first():
            return sortCode
@app.route('/', methods=['GET', 'POST']) # Serves as a login page
def index():
    if request.method == 'POST':
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()
        account = Account.query.filter_by(username=username).first()#gets username and password to check they exist within the database

        if account and check_password_hash(account.password, password):
            session['username'] = username
            return redirect(url_for('Accounts'))
        else:
            return render_template("index.html", error="Invalid Username or Password")
    return render_template("index.html")

@app.route('/passwordReset', methods=['GET', 'POST']) #Allows user to reset password and changes it within database
def passwordReset():
    if request.method == 'POST':
        username = request.form.get('username')
        if not username:
            return render_template("passwordReset.html", error="Username is required")
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        if not new_password or not confirm_password:
            return render_template("passwordReset.html", error="Allfields are required")
        username = username.strip()
        new_password = new_password.strip()
        confirm_password = confirm_password.strip()
        account = Account.query.filter_by(username=username).first()
        if not account:
            return render_template("passwordReset.html", error="Account not found")
        if new_password != confirm_password:
            return render_template("passwordReset.html", error="Passwords do not match")
        hashed_password = generate_password_hash(new_password, method='pbkdf2:sha256') # Password Based Key Derivation Function 2 for added security for password
        account.password = hashed_password
        try:
            db.session.commit()
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            render_template("passwordReset.html", error="Error")
    return render_template("passwordReset.html")
@app.route('/register', methods=['GET', 'POST']) #Allows users to make new accounts and creates their first bank account
def register():
    if request.method == 'POST':
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()

        hashedPassword = generate_password_hash(password, method='pbkdf2:sha256') # Password Based Key Derivation Function 2 for added security for password

        accountNumber = generateAN() #generates random account number
        sortCode = generateSC() #generates a random sort code

        new_user = Account(username=username, password=hashedPassword, sortCode=sortCode, accountNumber=accountNumber)
        try:
            db.session.add(new_user)
            db.session.flush()
            newbankaccount = BankAccount(balance=0.00, account_id=new_user.id)
            db.session.add(newbankaccount)
            db.session.commit()
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            return render_template("register.html", error="Username already exists")
    return render_template("register.html")

@app.route('/Account') #Serves as a home page and creates an account
def Accounts():
    username = session.get('username')
    if username:
        account = Account.query.filter_by(username=username).first()
        if account:
            if account.bank_account:
                return render_template("accounts.html", username=account.username, accountnumber=account.accountNumber, sortcode=account.sortCode, balance=account.bank_account.balance)
            else:
                return render_template("accounts.html", username=account.username, accountnumber=account.accountNumber, sortcode=account.sortCode, balance ="Bank Account Not Found")
    return redirect(url_for('index'))

@app.route('/AccountSummary') #Shows balance and transactions as well as allowing users to send money to payees
def AccountSummary():
    username = session.get('username')
    if username:
        account = Account.query.filter_by(username=username).first()
        if account:
            return render_template("accountSummary.html", balance=account.bank_account.balance)
@app.route('/logout') #closes the session
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

@app.route('/selectPayee')#Allows user to select who they want to send money to and then send it
def selectPayee():
    return render_template("selectPayee.html")

@app.route('/addPayee')#adds a new payee for users to send money to again if they want to
def addPayee():
    if request.method == 'POST':
        name=request.form.get('name').strip()
        accountnumber=request.form.get('accountnumber').strip()
        sortcode=request.form.get('sortcode').strip()
        if not name or not accountnumber or not sortcode:
            return render_template("addPayee.html", error="All fields are required")
        newpayee = Payee(name=name, accountnumber=accountnumber, sortcode=sortcode)#creates a newpayee and adds to database
        try:
            db.session.add(newpayee)
            db.session.commit()
            return redirect(url_for('selectPayee'))
        except Exception as e:
            db.session.rollback()
            return render_template("addPayee.html", error="Error")
    return render_template("addPayee.html")

if __name__ == '__main__':
    with app.app_context():
        db.create_all() #Initialises all the databases

app.run(port=8080, debug=True)#runs the app
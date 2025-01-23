import os
#received help from a friend on Discord (Zi)
#learned how to insert columns at https://www.w3schools.com/sql/sql_alter.asp

from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from tempfile import mkdtemp
from werkzeug.exceptions import default_exceptions, HTTPException, InternalServerError
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required, lookup, usd

db = SQL("sqlite:///finance.db")

# API_KEY
# export API_KEY=pk_3142b8f25f584f958e90790311d4dc28
# export FLASK_APP=application
# export FLASK_ENV=developement
# Configure application
app = Flask(__name__)
#global variable
USERS = {}
information = []
dup = []
shares2 = []

# Discussed with Zi. A friend on discord
# Ensure templates are auto-reloaded
app.config["TEMPLATES_AUTO_RELOAD"] = True


# Ensure responses aren't cached
@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


# Custom filter
app.jinja_env.filters["usd"] = usd

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_FILE_DIR"] = mkdtemp()
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///finance.db")

# Make sure API key is set

if not os.environ.get("API_KEY"):
    raise RuntimeError("API_KEY not set")


@app.route("/")
@login_required
def index():
    """Show portfolio of stocks"""
    if request.method == 'GET':
        print(db.execute("SELECT * FROM users"))
        amount1 = db.execute("SELECT cash FROM users WHERE id = ?", session['user_id'])
        totalcash = 0
        yourcash = amount1[0]['cash']
        stocks_of_user = db.execute("SELECT DISTINCT(stocks) FROM buy WHERE username = (SELECT username FROM users WHERE id = ?)", session["user_id"])
        current_price = []
        for stock in range(len(stocks_of_user)):
            stock_name = stocks_of_user[stock]["stocks"]
            stock_price = lookup(stock_name)['price']
            current_price.append(stock_price)

        # if db.execute("SELECT different.shares FROM different JOIN users ON different.username = users.username WHERE users.id = ?",session["user_id"]) == None:
        samount = db.execute("SELECT DISTINCT(stocks),shares FROM buy WHERE username = (SELECT username FROM users WHERE id = ?)", session["user_id"])
        for shares in samount:
            if shares['shares'] == 0:
                db.execute("DELETE FROM buy WHERE shares = 0")
        TOTAL = db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"])
        cash = db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"])
        amount = cash[0]['cash']
        TOTAL2 = TOTAL[0]['cash']
        bought = db.execute("SELECT DISTINCT(stocks),company,shares,price FROM buy WHERE username = (SELECT username FROM users WHERE id = ?)",session["user_id"])
        for total in range(len(bought)):
            totalcash += bought[total]['shares'] * bought[total]['price']
        totalcash = totalcash + amount1[0]['cash']
        return render_template("index2.html", TOTAL=TOTAL2, dup=bought, cash=totalcash, current_price=current_price)


@app.route("/buy", methods=["GET", "POST"])
@login_required

def buy():
    """Buy shares of stock"""
    if request.method == "POST":
        name = db.execute("SELECT username FROM users WHERE id = ?", session['user_id'])
        cash = db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"])
        cash2 = cash[0]['cash']
        totalshares = 0
        #sharesamount = db.execute("SELECT shares FROM buy WHERE username = (SELECT id FROM users WHERE id = ?)", session["user_id"])

       # shares2 = db.execute("SELECT shares FROM buy JOIN users ON users.username = buy.username WHERE users.id = ?", session["user_id"])
        #print("SHARES IN TABLE: ",shares2)
        shares = request.form.get("shares")
        if shares.isnumeric() == False:
            return apology("Invalid amount of shares")
        symbol3 = request.form.get("symbol")
        #name2 = lookup(symbol3)
        symbolname = lookup(symbol3)

        #db.execute("UPDATE buy SET username = (SELECT username FROM users WHERE id = ?)",session["user_id"])
        if symbolname == None or not symbol3:
            return apology("Invalid symbol")

        price2 = symbolname["price"]

        if not shares:
            return apology("Enter amount of shares")

        if int(shares) < 1:
            return apology("Invalid amount of shares")
        cost = price2 * int(shares)
        if cost > cash2:
            return apology("Can't afford these many shares")
        check = False
        cash2 = cash2 - cost
        db.execute("UPDATE users SET cash = ? WHERE id = ?", cash2, session["user_id"])
        db.execute("INSERT INTO sell(username) VALUes(?)", name[0]['username'])
        db.execute("INSERT INTO buy(stocks,shares,price,company,total,username) VALUES(?,?,?,?,?,?)", symbol3, shares, price2, symbolname['name'], price2*int(shares), name[0]['username'])
        db.execute("INSERT INTO history(symbol,shares,price,username) VALUES(?,?,?,?)", symbol3, shares, price2, name[0]['username'])
        sharesamount = db.execute("SELECT DISTINCT(shares),stocks FROM buy WHERE stocks = ? AND username = (SELECT username FROM users WHERE id = ?)", symbol3, session["user_id"])
        for x in range(len(sharesamount)):
            totalshares += sharesamount[x]['shares']
        db.execute("UPDATE buy SET shares = ? WHERE username = ? AND stocks = ?", totalshares, name[0]['username'], symbol3)

        return redirect("/")


    else:
        return render_template("buy.html")





@app.route("/history")
@login_required
def history():
    """Show history of transactions"""
    allinfo = db.execute("SELECT DISTINCT(time), symbol, shares, price FROM history WHERE username = (SELECT username FROM users WHERE id = ?) ORDER BY history.time", session['user_id'])
    return render_template("history.html", info=allinfo)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""

    # Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
        # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 403)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide password", 403)

        # Query database for username
        rows = db.execute("SELECT * FROM users WHERE username = ?", request.form.get("username"))
        name = request.form.get("username")
        # Ensure username exists and password is correct
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password")):
            return apology("invalid username and/or password", 403)

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]
        # Redirect user to home page
        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("login.html")


@app.route("/logout")
def logout():
    """Log user out"""

    # Forget any user_id
    session.clear()

    # Redirect user to login form
    return redirect("/")


@app.route("/quote", methods=["GET", "POST"])
@login_required
def quote():
    """Get stock quote."""
    if request.method == "POST":
        price = lookup(request.form.get("symbol"))
        if price == None:
            return apology("Invalid Symbol")
        name = price['name']
        return render_template("price.html", price=price, name=name)
    else:
        return render_template("quote.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""
    punctuation = False
    number = False
    length = False
    characters = False
    if request.method == "POST":
        if request.form.get("confirmation") != request.form.get("password"):
            return apology("Passwords are not the same!")

        if not request.form.get("username"):
            return apology("Missing Username")

        if not request.form.get("password"):
            return apology("Missing Password")

        if not request.form.get("confirmation"):
            return apology("You forgot to re-enter your password!")
        password = request.form.get("password")
        for x in password:
            if x == '!' or x == '?' or x == '.':
                punctuation = True
            if x.isnumeric() == True:
                number = True
            if isinstance(x, str) == True and x != '!' and x != '?' and x != '.':
                characters = True
        if len(password) >= 8:
            length = True
        check = db.execute("SELECT username FROM users WHERE username = ?", request.form.get("username"))
        if (len(check) > 0):
            return apology("Username Taken")
        if length == False or number == False or punctuation == False or characters == False:
            return apology("Password has to have and can only have punctuation, characters, numbers, and has to be at leats 8 characters long")

        check2 = db.execute("SELECT hash FROM users WHERE hash = ?", generate_password_hash(request.form.get("password")))
        if (len(check2) > 0):
            return apology("Password Taken")
        db.execute("INSERT INTO users (username,hash) VALUES(?,?)", request.form.get("username"), generate_password_hash(request.form.get("password")))
    else:
        return render_template("register.html")
    return redirect("/")


@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    s = []
    """Sell shares of stock"""
    # return apology("TODO")
    if request.method == 'GET':

        for x in (db.execute("SELECT DISTINCT(stocks) FROM buy WHERE username = (SELECT username FROM users WHERE id = ?)", session['user_id'])):
            db.execute("UPDATE buy SET stocks = ? WHERE stocks = ?", x['stocks'].upper(), x['stocks'])
        symbols = db.execute("SELECT DISTINCT(stocks) FROM buy WHERE username = (SELECT username FROM users WHERE id = ?)", session['user_id'])
        return render_template("sell.html", buy=symbols)
    else:
        shares = request.form.get("shares")
        symbol = request.form.get("symbol")
        if shares == None or symbol == None:
            return apology("Invalid amount of shares and/or no symbol selected")
        name = db.execute("SELECT username FROM users WHERE id = ?", session['user_id'])
        enter = 0 - int(shares)
        if not symbol:
            return apology("Enter Symbol")
        if not shares:
            return apology("Enter Shares Amount")
        cash = db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"])
        info = lookup(symbol)
        price = info['price']
        db.execute("INSERT INTO sell(symbol,shares,price) VALUES(?,?,?)", symbol, shares, price)
        db.execute("INSERT INTO history(symbol,shares,price,username) VALUES(?,?,?,?)", symbol, enter, price, name[0]['username'])
        amount = db.execute("SELECT shares FROM buy WHERE stocks = ? AND username = (SELECT username FROM users WHERE id = ?)", symbol, session['user_id'])
        if int(shares) > int(amount[0]['shares']):
            return apology("Not Enough Shares to Sell")
        left = int(amount[0]['shares']) - int(shares)
        cashnow = float(cash[0]['cash']) + (float(price) * int(shares))
        db.execute("UPDATE buy SET shares = ? WHERE stocks = ? AND username = (SELECT username FROM users WHERE id = ?)", left, symbol, session['user_id'])

        db.execute("UPDATE users SET cash = ? WHERE id = ?", cashnow, session['user_id'])
        return redirect("/")


def errorhandler(e):
    """Handle error"""
    if not isinstance(e, HTTPException):
        e = InternalServerError()
    return apology(e.name, e.code)


# Listen for errors
for code in default_exceptions:
    app.errorhandler(code)(errorhandler)

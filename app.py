from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///kutubxona.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# 1-jadval: Kitoblar
class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    available = db.Column(db.Boolean, default=True)
    loans = db.relationship('Loan', backref='book', lazy=True)

# 2-jadval: O'quvchilar
class Reader(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    loans = db.relationship('Loan', backref='reader', lazy=True)

# 3-jadval: Kitob berish va qaytarish (Ijara)
class Loan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    reader_id = db.Column(db.Integer, db.ForeignKey('reader.id'), nullable=False)
    issue_date = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime, nullable=False)
    returned = db.Column(db.Boolean, default=False)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    q = request.args.get('q', '')
    if q:
        books = Book.query.filter(Book.title.contains(q) | Book.author.contains(q)).all()
    else:
        books = Book.query.all()
    readers = Reader.query.all()
    loans = Loan.query.all()
    return render_template('index.html', books=books, readers=readers, loans=loans, q=q)

# Kitob qo'shish (Create)
@app.route('/add_book', methods=['POST'])
def add_book():
    title = request.form.get('title')
    author = request.form.get('author')
    if title and author:
        db.session.add(Book(title=title, author=author))
        db.session.commit()
    return redirect(url_for('index'))

# O'quvchi qo'shish (Create)
@app.route('/add_reader', methods=['POST'])
def add_reader():
    full_name = request.form.get('full_name')
    phone = request.form.get('phone')
    if full_name and phone:
        db.session.add(Reader(full_name=full_name, phone=phone))
        db.session.commit()
    return redirect(url_for('index'))

# Kitob berish (Create Loan + Update Book)
@app.route('/issue_book', methods=['POST'])
def issue_book():
    book_id = request.form.get('book_id')
    reader_id = request.form.get('reader_id')
    days = int(request.form.get('days', 7))
    book = Book.query.get(book_id)
    if book and book.available:
        due = datetime.utcnow() + timedelta(days=days)
        loan = Loan(book_id=book.id, reader_id=reader_id, due_date=due)
        book.available = False
        db.session.add(loan)
        db.session.commit()
    return redirect(url_for('index'))

# Kitobni qaytarib olish (Update)
@app.route('/return_book/<int:loan_id>')
def return_book(loan_id):
    loan = Loan.query.get(loan_id)
    if loan and not loan.returned:
        loan.returned = True
        loan.book.available = True
        db.session.commit()
    return redirect(url_for('index'))

# Kitobni o'chirish (Delete)
@app.route('/delete_book/<int:book_id>')
def delete_book(book_id):
    book = Book.query.get(book_id)
    if book and book.available:
        db.session.delete(book)
        db.session.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

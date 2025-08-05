from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///data.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# 用户模型
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(50), nullable=False)
    
    def __repr__(self):
        return f"User('{self.username}')"

# 消息模型
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user = db.relationship('User', backref=db.backref('messages', lazy=True))
    
    def __repr__(self):
        return f"Message('{self.content}', '{self.timestamp}')"

# 初始化数据库
with app.app_context():
    db.create_all()

# 路由
@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('chat'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username, password=password).first()
        
        if user:
            session['username'] = user.username
            session['user_id'] = user.id
            return redirect(url_for('chat'))
        else:
            return render_template('login.html', error='Invalid username or password')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        existing_user = User.query.filter_by(username=username).first()
        
        if existing_user:
            return render_template('register.html', error='Username already exists')
        
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/chat')
def chat():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # 获取最近10条消息
    messages = Message.query.order_by(Message.timestamp.desc()).limit(10).all()
    messages.reverse()  #反转列表，使最早的消息显示在最上面
    
    return render_template('chat.html', messages=messages)

@app.route('/send_message', methods=['POST'])
def send_message():
    if 'username' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'})
    
    content = request.form['content']
    user_id = session['user_id']
    
    if content.strip() == '':
        return jsonify({'success': False, 'error': 'Message is empty'})
    
    new_message = Message(content=content, user_id=user_id)
    db.session.add(new_message)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': {
            'content': content,
            'username': session['username'],
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    })

@app.route('/get_messages')
def get_messages():
    if 'username' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'})
    
    # 获取最近10条消息
    messages = Message.query.order_by(Message.timestamp.desc()).limit(10).all()
    messages.reverse()  #反转列表，使最早的消息显示在最上面
    
    message_list = []
    for message in messages:
        message_list.append({
            'content': message.content,
            'username': message.user.username,
            'timestamp': message.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    return jsonify({
        'success': True,
        'messages': message_list
    })

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('user_id', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
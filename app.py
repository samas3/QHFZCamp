from flask import *
app = Flask(__name__)

@app.route('/')
def hello_world():
    return 'Hello, World!'

@app.route('/hello')
def hello():
    return 'Hello, Flask!'

@app.route('/user/<username>')
def show_user_profile(username):
    return 'User %s' % username

@app.route('/post/<int:post_id>')
def show_post(post_id):
    return 'Post %d' % post_id

@app.route('/api', methods=['GET', 'POST'])
def api():
    if request.method == 'POST':
        return 'POST request'
    else:
        return 'GET request'
    
@app.route('/books/')
def show_all_books():
    books = ['Python', 'Java', 'Ruby']
    return [{'id': i, 'title': book} for i, book in enumerate(books)]

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
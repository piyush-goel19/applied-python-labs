import datetime, smtplib
from flask import Flask, abort, render_template, redirect, url_for, flash, request
from flask_bootstrap import Bootstrap5
from flask_ckeditor import CKEditor
from flask_login import UserMixin, login_user, LoginManager, current_user, logout_user, login_required
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import relationship, DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Text, ForeignKey
from functools import wraps

from sqlalchemy.util._collections_cy import List
from werkzeug.security import generate_password_hash, check_password_hash
# Import your forms from the forms.py
from forms import CreatePostForm, RegisterForm, LoginForm, CommentForm
import hashlib
from urllib.parse import urlencode


email = "piyush199438@gmail.com"
password = "mygajppwuhxpysov"

app = Flask(__name__)
ckeditor = CKEditor(app)
app.config['SECRET_KEY'] = '8BYkEfBA6O6donzWlSihBXox7C0sKR6b'
bootstrap = Bootstrap5(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///posts.db'

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
db.init_app(app)


login_manager = LoginManager()
login_manager.init_app(app)


class BlogPost(db.Model):
    __tablename__ = 'blog_posts'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(250), nullable=False, unique=True)
    subtitle: Mapped[str] = mapped_column(String(250), nullable=False)
    date: Mapped[str] = mapped_column(String(250), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    img_url: Mapped[str] = mapped_column(String(250), nullable=False)

    author_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id'))
    author: Mapped["User"] = relationship(back_populates="posts")

    comments: Mapped[List["BlogPostComment"]] = relationship(back_populates="post")


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(250), nullable=False)
    email: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    password: Mapped[str] = mapped_column(String(100), nullable=False)
    posts: Mapped[List["BlogPost"]] = relationship(back_populates="author")
    comments: Mapped[List["BlogPostComment"]] = relationship(back_populates="comment_author")


class BlogPostComment(db.Model):
    __tablename__ = 'comments'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(String(250), nullable=False)

    author_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id'))
    comment_author: Mapped["User"] = relationship(back_populates="comments")

    post_id: Mapped[int] = mapped_column(Integer, ForeignKey('blog_posts.id'))
    post: Mapped["BlogPost"] = relationship(back_populates="comments")


with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return db.get_or_404(User, int(user_id))

current_year = datetime.datetime.now().year

def send_email(content):
    with smtplib.SMTP('smtp.gmail.com', 587) as con:
        con.starttls()
        con.login(email, password)
        con.sendmail(
            from_addr=email,
            to_addrs="piyushgoel94@yahoo.com",
            msg=f"Subject: Piyush's Blog - New Message\n\n{content}"
        )
        print("Email sent!")

@app.template_filter('gravatar')
def gravatar_url(email, size=40, rating='g', default='retro', force_default=False):
    email_hash = hashlib.sha256(email.strip().lower().encode('utf-8')).hexdigest()
    params = urlencode({
        's': str(size),
        'd': default,
        'r': rating,
        'f': 'y' if force_default else ''
    })
    return f"https://gravatar.com/avatar/{email_hash}?{params}"


def admin_only(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user is None or current_user.id != 1:
            return abort(403)
        return f(*args, **kwargs)
    return decorated_function



@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if request.method == 'POST' and form.validate_on_submit():
        email = form.email.data
        password = form.password.data
        user = db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none()
        if user:
            flash('You have already signed up with that email, try log in instead!')
            return redirect(url_for('login'))
        else:
            new_user = User(
                name = form.username.data,
                email = email,
                password = generate_password_hash(password, method="pbkdf2:sha256", salt_length=8)
            )
            db.session.add(new_user)
            db.session.commit()
            login_user(new_user)
            return redirect(url_for('home'))
    return render_template("register.html", form=form, year=current_year)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data
        user = db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none()
        if user:
            if check_password_hash(user.password, form.password.data):
                login_user(user)
                return redirect(url_for('home'))
            else:
                flash('Invalid password! Please try again.')
                return redirect(url_for('login'))
        else:
            flash('This email does not exist. Please try again.')
            return redirect(url_for('login'))
    return render_template("login.html", form=form, year=current_year)


@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('home'))


@app.route('/')
def home():
    all_posts = db.session.execute(db.select(BlogPost)).scalars().all()
    return render_template('index.html', year=current_year, posts=all_posts)


@app.route('/post/<int:post_id>', methods=['GET'])
def post(post_id):
    comment_form = CommentForm()
    selected_post = db.session.query(BlogPost).get(post_id)
    blog_comments = db.session.execute(db.select(BlogPostComment).where(BlogPostComment.post == selected_post)).scalars().all()
    return render_template('post.html', post=selected_post, year=current_year, comments=blog_comments, form=comment_form)


@app.route('/post/<int:post_id>/comment', methods=['POST'])
def add_comment(post_id):
    if not current_user.is_authenticated:
        flash('You need to login or register to add a comment!')
        return redirect(url_for('login'))
    comment_post = db.session.query(BlogPost).get(post_id)
    form = CommentForm()
    new_comment = BlogPostComment(
        text=form.comment.data,
        author_id=current_user.id,
        post_id=comment_post.id,
        date=datetime.datetime.now().strftime("%B %d, %Y")
    )
    db.session.add(new_comment)
    db.session.commit()
    return redirect(url_for('post', post_id=post_id))


@app.route('/new-post', methods=['GET', 'POST'])
@admin_only
def new_post():
    form = CreatePostForm()
    if request.method == 'GET':
        return render_template('make-post.html', year=current_year, form=form, edit_post=False)
    else:
        new_post = BlogPost(
            title=form.title.data,
            subtitle=form.subtitle.data,
            date=datetime.datetime.now().strftime("%B %d, %Y"),
            body=form.body.data,
            img_url=form.img_url.data,
            author_id=current_user.id
        )
        db.session.add(new_post)
        db.session.commit()
        return redirect(url_for('home'))


@app.route('/edit-post/<int:post_id>', methods=['GET', 'POST'])
@admin_only
def edit_post(post_id):
    post_to_edit = db.session.execute(db.select(BlogPost).where(BlogPost.id == post_id)).scalar()
    if request.method == 'GET':
        edit_form = CreatePostForm(
            title=post_to_edit.title,
            subtitle=post_to_edit.subtitle,
            date=post_to_edit.date,
            body=post_to_edit.body
        )
        return render_template('make-post.html', year=current_year, form=edit_form, edit_post=True, id=post_id)
    else:
        form = CreatePostForm(request.form)
        post_to_edit.title = form.title.data
        post_to_edit.subtitle = form.subtitle.data
        post_to_edit.body = form.body.data
        post_to_edit.author_id = current_user.id
        post_to_edit.img_url = form.img_url.data
        db.session.commit()
        return redirect(url_for('post', post_id=post_id))


@app.route('/delete-post/<int:post_id>')
@admin_only
def delete_post(post_id):
    post_to_delete = db.session.execute(db.select(BlogPost).where(BlogPost.id == post_id)).scalar()
    db.session.delete(post_to_delete)
    db.session.commit()
    return redirect(url_for('home'))


@app.route('/about')
def about():
    return render_template('about.html', year=current_year)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'GET':
        return render_template('contact.html', year=current_year, method=request.method)
    else:
        content = f"Name: {request.form['name']}\nEmail: {request.form['email']}\nPhone: {request.form['phone']}\nMessage: {request.form['message']}"
        send_email(content)
        return render_template('contact.html', year=current_year, method=request.method)



if __name__ == '__main__':
    app.run(debug=True)
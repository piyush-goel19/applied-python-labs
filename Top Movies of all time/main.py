from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, FloatField
from wtforms.validators import DataRequired
import requests

app = Flask(__name__)
app.config['SECRET_KEY'] = '<CSRF_TOKEN_KEY>'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///movies.db'
AUTH_TOKEN = '<API_AUTH_TOKEN>'
TMDB_SEARCH_URL = 'https://api.themoviedb.org/3/search/movie'
TMDB_GET_DETAILS_URL = 'https://api.themoviedb.org/3/movie/'
TMDB_CONFIG_URL = "https://api.themoviedb.org/3/configuration"

headers = {
    'Authorization': 'Bearer ' + AUTH_TOKEN,
    "accept": "application/json"
}

bootstrap = Bootstrap5(app)

class Base(DeclarativeBase):
    pass

# CREATE DB
db = SQLAlchemy(model_class=Base)
db.init_app(app)

# CREATE TABLE
class Movie(db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    rating: Mapped[float] = mapped_column(Float, nullable=True)
    ranking: Mapped[int] = mapped_column(Integer, nullable=True)
    review: Mapped[str] = mapped_column(String, nullable=True)
    img_url: Mapped[str] = mapped_column(String, nullable=False)

# with app.app_context():
#     db.create_all()

class RateMovieForm(FlaskForm):
    rating = FloatField('Your Rating out of 10 e.g. 7.5', validators=[DataRequired()])
    review = StringField('Your Review', validators=[DataRequired()])
    submit = SubmitField(label='Done')

class AddMovieForm(FlaskForm):
    title = StringField('Movie Title', validators=[DataRequired()])
    submit = SubmitField(label='Add Movie')

def get_all_movies_by_matching_title(title):
    print(TMDB_SEARCH_URL)
    response = requests.get(TMDB_SEARCH_URL, params={"query":title}, headers=headers)
    movies_list = response.json().get('results')
    print(movies_list)
    return movies_list

def get_movie_by_id(id):
    response = requests.get(TMDB_GET_DETAILS_URL+id, headers=headers)
    movie_details = response.json()
    print(movie_details)
    return movie_details

def get_image_url(poster_path):
    config_response = requests.get(TMDB_CONFIG_URL, headers=headers)
    print(config_response.json())
    base_url = config_response.json().get('images').get('secure_base_url')
    return base_url + "w500" + poster_path



@app.route("/")
def home():
    movies = db.session.execute(db.select(Movie).order_by(Movie.rating)).scalars().all()
    for i in range(len(movies)):
        movies[i].ranking = len(movies) - i
    db.session.commit()

    return render_template("index.html", movies=movies)

@app.route('/edit', methods=['GET', 'POST'])
def update():
    form = RateMovieForm()
    movie_id = request.args.get('id')
    movie_to_update = db.session.execute(db.select(Movie).where(Movie.id == movie_id)).scalar()
    if request.method == 'POST' and form.validate_on_submit():
        movie_to_update.rating = form.rating.data
        movie_to_update.review = form.review.data
        db.session.commit()
        return redirect(url_for('home'))
    return render_template("edit.html", movie=movie_to_update, form=form)

@app.route('/delete')
def delete():
    movie_id = request.args.get('id')
    movie_to_delete = db.session.execute(db.select(Movie).where(Movie.id == movie_id)).scalar()
    db.session.delete(movie_to_delete)
    db.session.commit()
    return redirect(url_for('home'))

@app.route('/add', methods=['GET', 'POST'])
def add():
    add_form = AddMovieForm()
    if request.method == 'POST' and add_form.validate_on_submit():
        title = add_form.title.data
        movies = get_all_movies_by_matching_title(title)
        return render_template("select.html", movies=movies, form=add_form)
    return render_template("add.html", form=add_form)

@app.route('/search')
def searchAndAdd():
    movie_id = request.args.get('id')
    movie = get_movie_by_id(movie_id)
    new_movie = Movie(
        title=movie['title'],
        year=movie['release_date'].split('-')[0],
        description=movie['overview'],
        img_url=get_image_url(movie['poster_path'])
    )
    db.session.add(new_movie)
    db.session.commit()
    return redirect(url_for('update', id=new_movie.id))


if __name__ == '__main__':
    app.run(debug=True)

import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash
from .extensions import db
from .models import User


@click.command("create-admin")
@click.option("--username", prompt=True, help="Admin username")
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True, help="Admin password")
@with_appcontext
def create_admin_command(username: str, password: str):
    clean_username = username.strip()
    if len(clean_username) < 3 or len(clean_username) > 32:
        raise click.ClickException("Username must be 3–32 characters long.")
    if len(password) < 8 or len(password) > 128:
        raise click.ClickException("Password must be 8–128 characters long.")
    if User.query.filter_by(username=clean_username).first() is not None:
        raise click.ClickException(f"Username '{clean_username}' is already taken.")

    admin = User(
        username=clean_username,
        password_hash=generate_password_hash(password),
        role="admin",
    )
    db.session.add(admin)
    db.session.commit()
    click.echo(f"Created admin user '{admin.username}' (id={admin.id}, role={admin.role}).")
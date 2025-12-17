from sqlmodel import SQLModel, Field, Session, create_engine, select
from datetime import datetime

class Users(SQLModel, table=True):
    __tablename__ = 'users'
    
    id: int | None = Field(primary_key=True)
    name: str | None
    email: str | None
    password: str | None
    token: str | None = Field(default=None)
    created_at: datetime | None
    deleted_at: datetime | None = Field(default=None)

conn = 'mysql+pymysql://root:@127.0.0.1:3306/fastapibe'
engine = create_engine(conn)

SQLModel.metadata.create_all(engine)

def create_user(user):
    with Session(engine) as session:
        user.created_at = datetime.now()
        
        session.add(user)
        session.commit()
        session.close()

def first(email):
    with Session(engine) as session:
        statement = select(Users).where(Users.email == email)
        result = session.exec(statement)
        
        return result.first()
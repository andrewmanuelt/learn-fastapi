import jwt
import uvicorn

from fastapi import FastAPI, Depends, HTTPException, status, Form
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse

from jwt.exceptions import InvalidTokenError

from pydantic import BaseModel

from pwdlib import PasswordHash
from datetime import datetime, timedelta
from typing import Annotated
from pydantic import BaseModel

from model import Users, create_user, first

app = FastAPI()
hasher = PasswordHash.recommended()
oauth_scheme = OAuth2PasswordBearer(tokenUrl='token')

SECRET_KEY = 'LOREMIPSUM'
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRES = 120

class UserLoginData(BaseModel):
    email: str 
    password: str

class UserRegisterData(BaseModel):
    username: str 
    email: str
    password: str
    
@app.post('/register')
async def register(
    username: str = Form(),
    email: str = Form(),
    password: str = Form()  
):

    UserRegisterData(
        username=username,
        email=email,
        password=password
    )
    
    userdata = get_user(email)
    
    if userdata is not None:
        return JSONResponse(
            content={
                'message': 'user already exists !'
            },
            status_code=413   
        )
    
    user = Users(
        name=username,
        email=email,
        password=hash_password(password),
    )
    
    create_user(user)
    
    token = create_access_token({
        'username': username,
        'email': email,
    })
    
    return {
        'message': 'ok',
        'username': username,
        'email': email,
        'token': token
    }
        
@app.post('/login')
async def login(
    email: str = Form(),
    password: str = Form()
):
    UserLoginData(email=email, password=password)
    
    userdata = authenticate_user(email=email, password=password)
    
    if not userdata:
        return JSONResponse(
            content={
                'message': 'unauthenticated',
            },
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    
    return {
        'message': 'success',
        'username': userdata['name'],
        'email': userdata['email'],
        'token': create_access_token(userdata)
    }

def create_access_token(data: dict, expires: timedelta | None = None):
    data = {key: value for key, value in data.items() if key in ['username', 'email']}
    to_encode = data.copy()
    if expires:
        expire = datetime.now() + timedelta(minutes=timedelta)
    else:
        expire = datetime.now() + timedelta(minutes=ACCESS_TOKEN_EXPIRES)
    to_encode.update({'exp': expire})
    to_encode.update({'sub': data['email']})
    encoded_jwt = jwt.encode(to_encode, key=SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

@app.get('/test')
async def test(token: str = Depends(oauth_scheme)):
    exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                'message': 'unauthorized'
            }
        )

    try: 
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get('sub')
        if email is None:
            raise exception
        token_data = TokenData(email=email)
    except InvalidTokenError:
        raise exception
        
    return {'token': token}

@app.get('/')
async def index():
    strpass = hash_password(pwd)
    
    user = Users(
        name=name,
        email=email,
        password=strpass,
        created_at=datetime.now()
    )
    
    result = get_user(email)
    if len(list(result)) >= 1:
        return {
            'message': 'user already exists !',
            'data': result
        }
    
    create_user(user)
    
    return {
        'message': 'ok',
        'data' : {
            'name': name,
            'email': email,
            'password': strpass,
            'created_at': datetime.now()   
        }
    }

def get_user(email):
    return None if first(email) is None else dict(first(email))

class TokenData(BaseModel):
    email: str | None = None
    
async def get_current_user(token: Annotated[str, Depends(oauth_scheme)]):
    exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='unauthenticated',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    
    try: 
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get('sub')
        if email is None:
            raise exception
        token_data = TokenData(email=email)
    except InvalidTokenError:
        raise exception
    user = get_user(token_data.email)
    if user is None:
        raise exception
    return user
    
def verify_password(password, hash) -> bool:
    return hasher.verify(password, hash)
    
def hash_password(password) -> str:
    return hasher.hash(password)

def authenticate_user(email, password):
    user = get_user(email)
    
    if not user:
        return {
            'message': 'user not exists !'
        } 
    
    if not verify_password(password, user['password']):
        return {
            'message': 'wrong password !',
        } 
    
    return user

if __name__ == '__main__':
    uvicorn.run('main:app', host='127.0.0.1', port=9090, reload=True)
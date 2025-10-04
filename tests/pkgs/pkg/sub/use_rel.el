# module that uses relative imports
from ..mod import VALUE as MODVAL
from . import other as O
X = MODVAL + O['THING']

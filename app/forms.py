from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length

class Function1Form(FlaskForm):
    input_field = StringField('输入字段', validators=[DataRequired(), Length(min=2, max=50)])
    submit = SubmitField('提交')

class Function2Form(FlaskForm):
    text_area = TextAreaField('文本区域', validators=[DataRequired(), Length(min=10, max=500)])
    submit = SubmitField('提交')
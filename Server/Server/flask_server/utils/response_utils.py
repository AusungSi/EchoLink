import json


def response_success(data):
    return json.dumps({'code':200,'data':data}, ensure_ascii=False)

def response_error(data):
    return json.dumps({'code':500,'data':data}, ensure_ascii=False)
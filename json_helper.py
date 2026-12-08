def json_default(data):
    if isinstance(data, set):
        return list(data)
    else:
        raise TypeError("Data of type " + str(type(data)) + "is not JSON serializable.")
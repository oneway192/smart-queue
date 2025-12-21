def text_to_vector(text: str) -> list[float]:
    """
    Простейшая векторизация:
    берём длины слов и нормализуем
    """
    words = text.lower().split()
    vector = [len(w) for w in words[:10]]

    # дополняем до 10
    while len(vector) < 10:
        vector.append(0)

    return vector

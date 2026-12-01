
def calculate_wape(actual, forecast):
    total_error = 0
    total_actual = 0

    for i in range(len(actual)):
        total_error += abs(actual[i] - forecast[i])
        total_actual += actual[i]

    if total_actual == 0:
        return 0.0

    return total_error / total_actual

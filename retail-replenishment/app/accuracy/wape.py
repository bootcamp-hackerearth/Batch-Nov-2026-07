def calculate_wape(actual, predicted):
    if len(actual) != len(predicted):
        raise ValueError("actual and predicted must have the same length")
    if any(value < 0 for value in actual) or any(value < 0 for value in predicted):
        raise ValueError("values cannot be negative")
    denominator = sum(actual)
    if denominator == 0:
        raise ValueError("WAPE is undefined when total actual demand is zero")
    return sum(abs(a - p) for a, p in zip(actual, predicted)) / denominator * 100

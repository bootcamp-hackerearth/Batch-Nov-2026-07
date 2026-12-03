def create_demand_adjuster(percentage):

    def adjust_demand(demand):
        return demand + (demand * percentage / 100)

    return adjust_demand
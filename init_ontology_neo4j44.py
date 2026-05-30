from ontology_neo4j44 import init_dmo_v1, ontology_rules


if __name__ == "__main__":
    result = init_dmo_v1()
    print("initialized:", result)
    for row in ontology_rules("DMO-V1"):
        print(row)

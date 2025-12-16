import json
import sys 

def loadCircuitDescriptor(filepath):
    with open(filepath, "r") as f:
        descriptor = json.load(f)

    return descriptor

def baseName(descriptor):
    desc = descriptor
    words = desc["circuit_name"].split()
    base_name = "_".join(words[:(len(words)-1)]).lower()

    return base_name

def generateCode(descriptor: dict) -> str:
    circuit_name = descriptor["circuit_name"]

    code_lines = [ 
        "from qmlroot.CircuitObject import CircuitObject\n",
        f"circuit = CircuitObject({repr(circuit_name)})"
    ]   

    for q in descriptor.get("qubits", []):
        code_lines.append(f"circuit.qubits.append({q})")
    for r in descriptor.get("classical_registers", []):
        code_lines.append(f"circuit.classical_registers.append({r})")
    for comp in descriptor.get("components", []):
        code_lines.append(f"circuit.components.append({comp})")
    for conn in descriptor.get("connections", []):
        code_lines.append(f"circuit.connections.append({conn})")

    code_lines.append("base_name = circuit.baseName()")
    code_lines.append("circuit.drawCustom(f\"qmlroot/png_dir/{base_name}_dag.png\")")
    code_lines.append("oq3 = circuit.toQASM3()")
    code_lines.append("#print(oq3)")
    # code_lines.append("qc = circuit.toQiskit()")
    # code_lines.append("print(qc)")
    return "\n".join(code_lines)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 code_gen.py <circuit_descriptor_json>")
        sys.exit(1)

    desc_file = sys.argv[1]
    descriptor = loadCircuitDescriptor(desc_file)
    generated_code = generateCode(descriptor)

    base_name = baseName(descriptor)
    output_file = f"{base_name}_generator.py"
    with open(f"qmlroot/circ_obj/{output_file}", "w") as f:
        f.write(generated_code)

    print(f"Generated code saved to circ_obj.{output_file}")
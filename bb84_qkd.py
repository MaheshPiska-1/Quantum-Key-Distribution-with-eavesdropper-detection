"""BB84 Quantum Key Distribution with eavesdropper detection.
"""
import numpy as np
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

rng = np.random.default_rng(42)               # fixed seed: repeatable results
sampler = StatevectorSampler(seed=rng)
THRESHOLD = 0.11                              # abort if error rate is above 11%

def encode(bits, bases):
    """One qubit per bit. Basis 0 = Z (|0>,|1>), basis 1 = X (|+>,|->)."""
    circuits = []
    for bit, basis in zip(bits, bases):
        qc = QuantumCircuit(1)
        if bit:
            qc.x(0)                           # set the bit value
        if basis:
            qc.h(0)                           # switch to the X basis
        circuits.append(qc)
    return circuits

def measure(circuits, bases):
    """Measure each qubit once (1 shot) in the chosen basis."""
    jobs = []
    for qc, basis in zip(circuits, bases):
        m = qc.copy()
        if basis:
            m.h(0)                            # rotate X basis back to Z
        m.measure_all()
        jobs.append(m)
    result = sampler.run(jobs, shots=1).result()
    return np.array([int(r.data.meas.get_bitstrings()[0]) for r in result])

def bb84(n=2000, p_eve=0.0):
    """Run one session. p_eve = fraction of qubits Eve intercepts."""
    a_bits, a_bases, b_bases, e_bases = rng.integers(0, 2, (4, n))
    channel = encode(a_bits, a_bases)

    # Eve measures, then sends a new qubit matching what she saw
    hit = np.flatnonzero(rng.random(n) < p_eve)
    if len(hit):
        e_bits = measure([channel[i] for i in hit], e_bases[hit])
        for i, qc in zip(hit, encode(e_bits, e_bases[hit])):
            channel[i] = qc

    b_bits = measure(channel, b_bases)

    # Sifting: keep positions where Alice's and Bob's bases match
    same = a_bases == b_bases
    a_key, b_key = a_bits[same], b_bits[same]

    # Compare half of the sifted bits in public, then throw them away
    check = np.zeros(len(a_key), dtype=bool)
    check[rng.choice(len(a_key), len(a_key) // 2, replace=False)] = True
    qber = float(np.mean(a_key[check] != b_key[check]))
    return len(a_key), qber, a_key[~check], b_key[~check]

def xor_cipher(message, key):
    """One-time pad: XOR each message bit with a fresh key bit."""
    bits = np.unpackbits(np.frombuffer(message, dtype=np.uint8))
    assert len(key) >= len(bits), "key too short"
    return np.packbits(bits ^ key[:len(bits)].astype(np.uint8)).tobytes()

if __name__ == "__main__":
    demo = encode([1], [1])[0]
    demo.measure_all()
    print(demo.draw())                        # screenshot this for the PPT

    rates = [0.0, 0.25, 0.5, 0.75, 1.0]
    qbers = []
    for p in rates:
        sifted, qber, a_key, b_key = bb84(p_eve=p)
        qbers.append(100 * qber)
        verdict = "ACCEPT" if qber <= THRESHOLD else "ABORT"
        print(f"p_eve={p:.2f}  sifted={sifted}  QBER={qber:.1%}  {verdict}")
        if p == 0.0:
            cipher = xor_cipher(b"QUANTUM", a_key)
            print("encrypted:", cipher.hex(), " decrypted:", xor_cipher(cipher, b_key))

    plt.plot(rates, qbers, "o-", label="Measured")
    plt.plot(rates, [25 * p for p in rates], "--", label="Theory (25% x p_eve)")
    plt.axhline(100 * THRESHOLD, color="red", label="11% threshold")
    plt.xlabel("Fraction intercepted (p_eve)")
    plt.ylabel("QBER (%)")
    plt.legend()
    plt.savefig("qber_vs_eve.png", dpi=150)
    plt.show()

# Quantum-Key-Distribution-with-eavesdropper-detection
A Qiskit simulation of the BB84 protocol. Alice sends random bits as qubits in random bases, Bob measures them, and they keep matching-basis bits as a key. Full eavesdropping causes about 25% errors, so a high error rate triggers an abort, otherwise the key encrypts a message.

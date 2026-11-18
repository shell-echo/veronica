# r36 Provider content

This private candidate encodes finite content relations for the three Provider
facts and two configuration roles already allocated by accepted r36. It does not
authenticate an external issuer or current source and does not authorize
activation, dispatch or runtime use.

`provider.compare` requires complete canonical expected/actual fact objects and
exact allocation-plus-logical-identity keys. The three fact kinds are distinct;
lineage, scope, payload and its SHA-256 Digest are required. Payloads containing
future activation/binding references are rejected. Definition-bound basis and
binding-bound runtime roles have distinct immutable identities; basis cannot refer
to future binding or activation. Results remain unresolved, unusable and all
source/current/activation flags false.

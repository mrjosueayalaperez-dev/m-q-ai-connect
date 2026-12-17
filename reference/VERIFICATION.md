# Rev5 reference artifacts — copy verification

Copied into this repository on 2026-12-02 from
`~/workspace/connect-schema-revision-draft-rev5/` (the adopted, frozen
Rev5 reference location). The originals were NOT modified; their
SHA-256 fingerprints were recomputed after the copy and are identical
to the copies and to the values recorded in the adoption record
(`MQ-AI-CONNECT-ADOPTION-RECORD-REV5-2026-12-02.md`).

| Artifact | SHA-256 (copy) | SHA-256 (original, recomputed) | Match |
|---|---|---|---|
| MQ-AI-CONNECT-COMBINED-INTERFACE-SPEC-2026-11-29-DRAFT-REV5.md | 6b7a8565a0e8bb831a8c14aaf2362b91d671638a1877a9ebde48b5ca8302e55a | 6b7a8565a0e8bb831a8c14aaf2362b91d671638a1877a9ebde48b5ca8302e55a | YES |
| MQ-AI-CONNECT-ENVELOPE-SCHEMA-2026-11-29-DRAFT-REV5.json | 9e4396ffdf5f56ed4e5fa595f48dd0ea5f29052c00b0bcf2f6ae15bcd8eda2cb | 9e4396ffdf5f56ed4e5fa595f48dd0ea5f29052c00b0bcf2f6ae15bcd8eda2cb | YES |
| validate_envelope-DRAFT-REV5.py | 13dde7b19389ddc17f3c3d06da0c343ead61f6051922354e38367e31d3155bba | 13dde7b19389ddc17f3c3d06da0c343ead61f6051922354e38367e31d3155bba | YES |

Verification command (reproducible):

    cd reference/rev5 && sha256sum *

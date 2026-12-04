rule FieldOpsSampleRule {
    strings:
        $a = "SebastianCom FieldOps"
    condition:
        $a
}

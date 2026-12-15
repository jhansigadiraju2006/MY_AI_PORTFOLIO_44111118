# Corrected Code - Bug Fix

## **1. Objective**

The objective is to correct the document-parsing bug identified in the previous section. The original function did not properly handle Pandas `pd.NA` values, which caused missing document values to be treated as unrecognized documents.

### **2. Corrected Code**

The following code handles `None`, `pd.NA`, `NaN` and empty strings safely.

```
def parse_documents(raw: Any) -> tuple[set[str], list[str]]:
    """Split a semicolon-separated string into recognized and unrecognized documents."""

    if raw is None or pd.isna(raw) or not str(raw).strip():
        return set(), []

    found: set[str] = set()
    unknown: list[str] = []

    for item in str(raw).split(";"):
        key = re.sub(r"\s+", " ", item.strip().lower())

        if not key:
            continue

        if key in DOC_ALIASES:
            found.add(DOC_ALIASES[key])
        else:
            unknown.append(item.strip())

    return found, unknown
```

### **3. Explanation of the Fix**

The condition was updated to use:

```
pd.isna(raw)
```

This checks whether the input represents a missing value, including Pandas nullable values.

The function now returns empty collections when the input is missing instead of treating it as an unknown document.

### **4. Testing the Corrected Code**

**Test Case 1: Pandas missing value**

```
print(parse_documents(pd.NA))
```

Expected output:

```
(set(), [])
```

**Test Case 2: None value**

```
print(parse_documents(None))
```

Expected output:

```
(set(), [])
```

**Test Case 3: Empty string**

```
print(parse_documents(""))
```

Expected output:

```
(set(), [])
```

**Test Case 4: Valid documents**

```
print(parse_documents("Claim Form; Policy Copy"))
```

Expected output:

```
({"Claim Form", "Policy Copy"}, [])
```

### **5. Result**

The corrected function handles missing values properly and prevents unnecessary unrecognized-document warnings.

### **6. Conclusion**

This correction improves the reliability of document parsing and ensures that missing values are handled safely. Testing different input types also makes the application more robust.
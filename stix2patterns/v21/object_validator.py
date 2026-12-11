import re

from antlr4 import CommonTokenStream, InputStream

import stix2patterns.inspector

from .grammars.STIXPatternLexer import STIXPatternLexer
from .grammars.STIXPatternParser import STIXPatternParser

HASHES_REGEX = {
    "MD5": (r"^[a-fA-F0-9]{32}$", "MD5"),
    "MD6": (r"^(?:[a-fA-F0-9]{32}|[a-fA-F0-9]{40}|[a-fA-F0-9]{56}|"
            r"[a-fA-F0-9]{64}|[a-fA-F0-9]{96}|[a-fA-F0-9]{128})$", "MD6"),
    "RIPEMD160": (r"^[a-fA-F0-9]{40}$", "RIPEMD-160"),
    "SHA1": (r"^[a-fA-F0-9]{40}$", "SHA-1"),
    "SHA224": (r"^[a-fA-F0-9]{56}$", "SHA-224"),
    "SHA256": (r"^[a-fA-F0-9]{64}$", "SHA-256"),
    "SHA384": (r"^[a-fA-F0-9]{96}$", "SHA-384"),
    "SHA512": (r"^[a-fA-F0-9]{128}$", "SHA-512"),
    "SHA3224": (r"^[a-fA-F0-9]{56}$", "SHA3-224"),
    "SHA3256": (r"^[a-fA-F0-9]{64}$", "SHA3-256"),
    "SHA3384": (r"^[a-fA-F0-9]{96}$", "SHA3-384"),
    "SHA3512": (r"^[a-fA-F0-9]{128}$", "SHA3-512"),
    "SSDEEP": (r"^[a-zA-Z0-9/+:.]{1,128}$", "SSDEEP"),
    "WHIRLPOOL": (r"^[a-fA-F0-9]{128}$", "WHIRLPOOL"),
}


def verify_object(patt_data):
    error_list = []
    msg = "FAIL: '{}' is not a valid {} hash"

    # iterate over observed objects
    for type_name, comp in patt_data.comparisons.items():
        for obj_path, op, value in comp:
            if 'hashes' in obj_path:
                hash_selector = obj_path[-1]
                if hash_selector is not stix2patterns.inspector.INDEX_STAR:
                    hash_type = \
                        hash_selector.upper().replace('-', '').replace("'", "")
                    if hash_type in HASHES_REGEX:
                        if op in ("IN", "NOT IN"):
                            # The pattern has already passed grammar validation.
                            # Parse members without splitting quoted commas.
                            lexer = STIXPatternLexer(InputStream(value))
                            parser = STIXPatternParser(CommonTokenStream(lexer))
                            hash_values = (
                                (literal.getText(), literal.start.type == parser.StringLiteral)
                                for literal in parser.setLiteral().primitiveLiteral()
                            )
                            match_hash = re.fullmatch
                        else:
                            hash_values = [(value, True)]
                            match_hash = re.match
                        for hash_value, is_string in hash_values:
                            hash_string = hash_value.replace("'", "")
                            if not is_string or not match_hash(HASHES_REGEX[hash_type][0], hash_string):
                                error_list.append(
                                    msg.format(hash_string, hash_selector)
                                )
    return error_list

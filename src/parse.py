# Author: Adam Taha (xtahaa00)

# parser for IPP 2024/2025
# Parses SOL25 language and generates AST 
# Prints XML to stdout

# Components: Parser (Controller), Lexer, Semantic Analyzer, AST Generator, XML Generator

import sys
import argparse
from lark import Lark, UnexpectedInput, UnexpectedCharacters, UnexpectedToken, UnexpectedEOF, LarkError, Token, Tree

################################################################################
###################          Error Handling            ##########################
################################################################################

def error_exit(code):
    sys.exit(code)

# Error codes:
ERROR_CODES = {
    21: "Lexical error - Invalid tokens or characters in the input.",
    22: "Syntax error - Invalid structure or format of the program.",
    31: "Missing 'Main' or 'run' method.",
    32: "Undefined variable or class - Attempt to use an undefined reference.",
    33: "Arity mismatch - Wrong number of arguments in method calls.",
    34: "Variable name collision - Duplicate variable names in the same scope.",
    35: "Other semantic errors - General semantic issues not covered above."
}

################################################################################
###################          Error Classes             ##########################
################################################################################

class LexicalError(Exception): pass
class SyntaxError(Exception): pass
class Missing_Main_Or_Run(Exception): pass
class Undefined_Reference(Exception): pass
class ArityMismatch(Exception): pass
class VariableNameCollision(Exception): pass
class SemanticError(Exception): pass
class UnusedVariableError(Exception): pass



################################################################################
###################               Parser               ##########################
################################################################################

class Parser:
    def __init__(self, input_code):
        self.input_code = input_code
        self.lexer = Lexer(self.input_code)
        self.ast = None
        
    def parse(self):
        try:
            # Step 1 - Tokenize input
            tokens = self.lexer.tokenize()
            
            # Skip AST generation for empty input or comment only input
            if not tokens.children:
                print("No meaningful input to parse. Whitespace or comment only.")
                sys.exit(0)
            
            # Step 2 - Build AST
            self.ast = ASTGenerator(tokens).build_ast()
            
            # Step 2.1 - Print AST
            print("Generated AST:", self.ast)
            
            # Step 3 - Semantic analysis
            SemanticAnalyzer(self.ast).analyze()
            
            # Step 4 - Generate XML from AST
            xml = XMLGenerator(self.ast).generate_xml()
            
            # Step 5 - Print XML to stdout
            print(xml)
            sys.exit(0)
        
        # Error Handling
        except LexicalError:
            error_exit(21)
        except SyntaxError:
            error_exit(22)
        except Missing_Main_Or_Run:
            error_exit(31)
        except Undefined_Reference:
            error_exit(32)
        except ArityMismatch:
            error_exit(33)
        except VariableNameCollision:
            error_exit(34)
        except UnusedVariableError:
            error_exit(35)
        except SemanticError:
            error_exit(35)
            
        except Exception as e:
            print(f"Unexpected error: {e}", file=sys.stderr)
            error_exit(1)

################################################################################
###################         Command Line Args           ########################
################################################################################

def print_help():
    help_message = """
SOL25 Language Parser
---------------------

Usage:
  python3 parse.py < input.sol25

Description:
  Parses source code written in the SOL25 language and generates an Abstract Syntax Tree (AST).
  Outputs the AST in XML format to stdout.

Arguments:
  --help                Show this help message and exit.

Error Codes:
  21 - Lexical error: Invalid tokens or characters in the input.
  22 - Syntax error: Invalid structure or format of the program.
  31 - Missing 'Main' or 'run' method.
  32 - Undefined variable or class: Attempt to use an undefined reference.
  33 - Arity mismatch: Wrong number of arguments in method calls.
  34 - Variable name collision: Duplicate variable names in the same scope.
  35 - Other semantic errors: General semantic issues not covered above.

Example:
  python3 parse.py < input.sol25   # Parses and outputs XML
"""
    print(help_message)
    sys.exit(0)

def parse_args():
    parser = argparse.ArgumentParser(
        description="SOL25 Language Parser - Generates AST and outputs XML.",
        add_help=False
    )

    parser.add_argument(
        '--help',
        action='store_true',
        help='Show this help message and exit.'
    )

    args = parser.parse_args()

    if args.help:
        print_help()

################################################################################
###################               Lexer                ##########################
################################################################################

# SOL25 Grammar definition
sol25_grammar = r"""
?program: class_def program
        | 

class_def: "class" CID ":" CID "{" method_def "}"

method_def: selector block_literal method_def
          | 

selector: ID
        | ID_COLON selector_tail

selector_tail: ID_COLON selector_tail
             | STR selector_tail   // <-- Allow strings in selectors
             | 

block_literal: "[" block_par "|" block_stat? "]"

block_par: (COLON_ID)* 
         

block_stat: expr "." block_stat
          | ID ":=" expr "." block_stat
          |

expr: expr_base expr_tail

expr_tail: ID_COLON expr expr_tail
         | ID
         |

expr_sel: ID_COLON expr_base expr_sel
        | ID_COLON expr_sel
        |

expr_base: INT
         | STR
         | ID
         | CID
         | block_literal
         | "(" expr ")"
         | SELF
         | SUPER
         | NIL
         | TRUE
         | FALSE
         | CLASS

SELF: "self"
SUPER: "super"
NIL: "nil"
TRUE: "true"
FALSE: "false"
CLASS: "class"

ID: /(?!self|super|nil|true|false|class)[a-z_][a-zA-Z0-9_]*/
ID_COLON: /(?!self|super|nil|true|false|class)[a-z_][a-zA-Z0-9_]*:/
COLON_ID: /:(?!self|super|nil|true|false|class)[a-z_][a-zA-Z0-9_]*/

CID: /[A-Z][a-zA-Z0-9]*/  
INT: /[+-]?[0-9]+/


STR: /'([^'\\]|\\['\\n])*'/ 

%import common.WS
%ignore WS
%ignore /"[^"]*"/

"""

# Create Lark parser
sol25_parser = Lark(sol25_grammar, start="program", parser="lalr")

class Lexer:
    def __init__(self, input_code):
        self.input_code = input_code
    
    def tokenize(self):
        try:
            tree = sol25_parser.parse(self.input_code)
            return tree
        
        except UnexpectedCharacters as e:
            raise LexicalError(
                f"Invalid token at line {e.line}, column {e.column}\n{e.get_context(self.input_code)}"
            )
        
        except (UnexpectedEOF, UnexpectedToken) as e:
            raise SyntaxError(
                f"Invalid syntax at line {e.line}, column {e.column}\n{e.get_context(self.input_code)}"
            )
        
        except LarkError as e:
            raise LexicalError(f"Invalid token: {e}")


################################################################################
###################              AST Nodes               ########################
################################################################################

class ASTNode:
    def __init__(self, type, value=None, children=None):
        self.type = type
        self.value = value
        self.children = children or []
        
    def __repr__(self):
        return f"{self.type}({self.value}, {self.children})"

class ClassNode(ASTNode):
    def __init__(self, name, parent, methods=None):
        super().__init__('Class', name, methods or [])
        self.parent = parent

class MethodNode(ASTNode):
    def __init__(self, name, body=None, block_arity=0):
        super().__init__('Method', name, body or [])
        self.block_arity = block_arity

class ExpressionNode(ASTNode):
    def __init__(self, operator, operands=None):
        super().__init__('Expression', operator, operands or [])

class LiteralNode(ASTNode):
    def __init__(self, value):
        super().__init__('Literal', value)

class IdentifierNode(ASTNode):
    def __init__(self, name):
        super().__init__('Identifier', name)

################################################################################
###################         AST Generator              ##########################
################################################################################

class ASTGenerator:
    def __init__(self, parse_tree):
        self.parse_tree = parse_tree

    def build_ast(self):
        if self.parse_tree.data == "program":
            return self._build_program(self.parse_tree)

    def _build_program(self, tree):
        classes = []
        for child in tree.children:
            if child.data == "class_def":
                classes.append(self._build_class(child))
        return ASTNode('Program', children=classes)

    def _build_class(self, tree):
    # Extract class name and parent
        name = tree.children[0].value if isinstance(tree.children[0], Token) else tree.children[0].children[0].value
        parent = tree.children[1].value if isinstance(tree.children[1], Token) else tree.children[1].children[0].value
        if parent == "" or parent == "nil":
            parent = None

    # Build methods
        methods = [self._build_method(m) for m in tree.children[2:]]
        return ClassNode(name, parent, methods)


    def _build_method(self, tree):
        name = tree.children[0].value if isinstance(tree.children[0], Token) else tree.children[0].children[0].value
    
        body = self._build_block(tree.children[1])
        block_arity = len(body['params'])

        print(f"DEBUG: Method Name: {name}")
        
        method_node = MethodNode(name, body)
        method_node.block_arity = block_arity
        return method_node

    def _build_identifier(self, token):
        if isinstance(token, Token):
            return IdentifierNode(token.value)
        raise ValueError(f"Invalid token for identifier: {token}")


    def _build_block(self, tree):
        if len(tree.children) == 0:
            return []

        params = []
for child in tree.children:
    if isinstance(child, Tree) and child.data == "block_par":
        params.extend(
            [self._build_identifier(p) for p in child.children if isinstance(p, Token) and p.type == "COLON_ID"]
        )


        body = self._build_statements(tree.children[-1])

        print(f"DEBUG: Block Params: {params}")
        print(f"DEBUG: Block Body: {body}")
        
        return {'params': params, 'body': body}

    def _build_statements(self, tree):
        body = []
        for child in tree.children:
            if isinstance(child, Tree):
                if child.data == 'assignment':
                    body.append(self._build_assignment(child))
                elif child.data == 'method_call':
                    body.append(self._build_method_call(child))
                elif isinstance(child, Token):
                    pass
        return body
                

    def _build_assignment(self, tree):
        target = self._build_expression(tree.children[0])
        value = self._build_expression(tree.children[1])
        return {'target': target, 'value': value}

    def _build_expression(self, tree):
        if tree.data == "expr_base":
            child = tree.children[0]
            if isinstance(child, Token):
                if child.type == "INT":
                    return LiteralNode(int(child.value))
                if child.type == "STR":
                    return LiteralNode(child.value)
                if child.type == "ID":
                    return IdentifierNode(child.value)
                if child.type == "CID":
                    return IdentifierNode(child.value)
                if child.type == "SELF":
                    return LiteralNode("self")
                if child.type == "SUPER":
                    return LiteralNode("super")
                if child.type == "TRUE":
                    return LiteralNode(True)
                if child.type == "FALSE":
                    return LiteralNode(False)
                if child.type == "NIL":
                    return LiteralNode(None)

        if tree.data == "expr_sel":
            selector = tree.children[0].children[0].value if isinstance(tree.children[0].children[0], Token) else None
            value = self._build_expression(tree.children[1])
            return ExpressionNode(selector, [value])

        if tree.data == "expr_tail":
            return self._build_expression(tree.children[0])

        if tree.data == "block_literal":
            return self._build_block(tree)

        raise ValueError(f"Unsupported expression type: {tree.data}")

    

################################################################################
################### Semantic Analyzer ##########################################
################################################################################

class SemanticAnalyzer:
    def __init__(self, ast_root):
        self.ast_root = ast_root
        # Keep a map of class_name -> ClassInfo
        self.known_classes = {}
        self._initialize_builtin_classes()

    def _initialize_builtin_classes(self):
        # DEBUG PURPOSES
        self.parent_resolution_failed = False
        #DEBUG PURPOSES
        builtins = ["Object", "Nil", "True", "False",
                    "Integer", "String", "Block"]
        for bc in builtins:
            self.known_classes[bc] = {
                "name": bc,
                "parent": None,  # or "Object" for all except "Object" itself
                "methods": {},   # Map selector -> arity (int)
                "is_builtin": True
            }

    def analyze(self):
         # Collect user classes (and detect redefinitions).  
         # Collect each class’s methods and method arities.  
         # Check that the class Main with a run method exists.  
         # Traverse method bodies (blocks) to check variables, collisions, etc.  


        # 1. collect class info
        self._collect_classes()
        
        # 2. resolve parent references without triggering Main check
        for cls_name, cls_info in self.known_classes.items():
            if not cls_info["is_builtin"] and cls_info["parent"] not in self.known_classes:
                raise SemanticError(32, f"Parent class '{cls_info['parent']}' is undefined.")
            
            if cls_info["is_builtin"]:
                continue
            parent_name = cls_info["parent"]
            if parent_name not in self.known_classes and parent_name is not None:
                # Skip Main check
                self.parent_resolution_failed = True
                raise Undefined_Reference(f"Undefined parent class '{parent_name}'.")
            
        # 3. Semantic check on class structure (without checking Main)
        self._check_all_classes()
        
        # 4. Check for Main class and run method
        if not self.parent_resolution_failed:
            self._check_main()

    def _collect_classes(self):
        # Traverse AST nodes, collect class info, and check for redefinitions and collisions with built-ins
        for cls_node in self.ast_root.children: 
            if not isinstance(cls_node, ClassNode):
                continue
            cls_name = cls_node.value
            parent_name = cls_node.parent
        
            self.known_classes[cls_name] = {
                "name": cls_name,
                "parent": parent_name,
                "methods": {},
                "is_builtin": False
            }

        # collect method definitions
        for method_node in cls_node.children:
            sel = method_node.value
            block_arity = method_node.block_arity  # from parse
            
            # if method is already defined in the same class
            if sel in self.known_classes[cls_name]["methods"]:
                raise SemanticError(35, f"Duplicate method '{sel}' in class '{cls_name}'.")
            self.known_classes[cls_name]["methods"][sel] = block_arity


    def _check_main(self):
        if "Main" not in self.known_classes:
            raise Missing_Main_Or_Run("Missing class 'Main'.")

        # check for 'run' method with arity 0
        main_info = self.known_classes["Main"]
        if "run" not in main_info["methods"]:
            raise Missing_Main_Or_Run("Missing method 'run' in class 'Main'.")
        
        arity = main_info["methods"]["run"]
        print(f"checking 'run' method arity: Excpected = 0, found = {arity}")
        if arity != 0:
            raise ArityMismatch("Arity mismatch in 'run' method in 'Main' class: " f"Expected 0, found {arity}.")

    def _resolve_class(self, class_name):
        # Check if class is built in or user-defined, else error
        if class_name not in self.known_classes:
            raise Undefined_Reference(f"Reference to undefined class '{class_name}'.")
        return self.known_classes[class_name]

    def _check_all_classes(self):
        # check for parent
        # block params vs loc. vars
        # references to other classes
        # undefined loc. vars
        # method call arity
        for class_name, info in self.known_classes.items():
            if info["is_builtin"]:
                # skip further checks on built-ins
                continue
            
            # 1. Check that parent class is known:
            parent_name = info["parent"]
            if parent_name not in self.known_classes:
                # DEBUG PURPOSES
                self.parent_resolution_failed = True
                # DEBUG PURPOSES
                raise Undefined_Reference(f"Parent class '{parent_name}' not found.")
            
            # resolve parent class
            self._resolve_class(parent_name)

            # 2. Traverse AST node for the class methods
            cls_node = next((node for node in self.ast_root.children if node.value == class_name), None)
            if not cls_node:
                # ? 
                continue

            #  analyze  block
            for method_node in cls_node.children:
                self._analyze_block(
                    block_node=method_node.children,
                    defining_class=class_name,
                    # arity
                    required_arity=method_node.block_arity 
                )

    def _analyze_block(self, block_node, defining_class, required_arity):
        """
        Recursively check a block node:
          - The block node has a list of parameters (all unique).
          - A list of statements (assignments).
          - Each assignment references a variable and an expression:
            * expression can be a literal, a var, a nested block, or a 'send' node.
          - For nested blocks, do the same checks recursively.
        """
        # 1. Collect the block’s parameters
        param_names = [p.value for p in block_node['params']]
        #param_names = block_node.param_names
        # MADE CHANGE HERE
        
        # Check for duplicates 
        if len(set(param_names)) != len(param_names):
            raise SemanticError(34, "Repeated parameter name in block definition.")

        # 2. For each statement in block:
        local_vars = set()  # track loc. vars
        for order_idx, statement in enumerate(block_node['body'], start=1):
            target_var = statement['target'].value

            # target_var collides with param name 
            if target_var in param_names or target_var in local_vars:
                raise VariableNameCollision(f"Variable '{target_var}' collides with existing name.")
            
            # Add the new variable to local set
            local_vars.add(target_var)
            
            
            used_vars = set()  # track used vars in the statement
            for order_idx, statement in enumerate(block_node['body'], start=1):
                target_var = statement['target'].value
                
                used_vars.add(target_var)
                
            unused_vars = set(param_names) - used_vars
            if unused_vars:
                raise UnusedVariableError(f"Unused variable(s): {', '.join(unused_vars)}.")

            # Recursively analyze the expression on the right side
            self._analyze_expression(
                expr_node=statement['value'],
                # The “visible” variables are the block’s parameters plus
                # those local vars that have already been assigned in
                # earlier statements
                visible_vars=(set(param_names) | local_vars),
                # for method calls, we need to check that the target class is known
                # or that references to “self” and “super” are valid in the context
                defining_class=defining_class
            )

    def _analyze_expression(self, expr_node, visible_vars, defining_class):
        """
        Check that all references are valid. 
        E.g., if it’s a variable reference, it must be in `visible_vars`. 
        If it’s a class-literal, it must be known. 
        If it’s a 'send' node, check the method call, etc.
        """
        if expr_node.kind == "variable":
            var_name = expr_node.var_name
            # 'nil', 'true', 'false', 'self', 'super' behave like variables
            if var_name not in visible_vars:
                # Not in local vars or parameters
                if var_name not in ("nil", "true", "false", "self", "super"):
                    raise SemanticError(32, f"Variable '{var_name}' is undefined.")
        
        elif expr_node.kind == "class_literal":
            cls_name = expr_node.value
            self._resolve_class(cls_name)  

        elif expr_node.kind == "block_literal":
            self._analyze_block(
                block_node=expr_node.block,
                defining_class=defining_class,
                required_arity=expr_node.block_arity
            )

        elif expr_node.kind == "send":
            # 1. analyze the receiver
            self._analyze_expression(expr_node.receiver, visible_vars, defining_class)

            # 2. check each argument
            for arg in expr_node.arguments:
                self._analyze_expression(arg, visible_vars, defining_class)

            selector = expr_node.selector

            # 3. check the method call
            if expr_node.receiver.kind == "class_literal":
                class_info = self._resolve_class(expr_node.receiver.value)

                if selector not in ("new", "from:"):
                    # Not a recognized built-in or user-defined class method
                    raise SemanticError(32, f"Unknown class method '{selector}' for class '{class_info['name']}'.")
                    
                arg_count = len(expr_node.arguments)
                if selector == "from:" and arg_count != 1:
                    raise ArityMismatch(f"Arity mismatch for '{selector}' in class '{class_info['name']}'.")

            elif expr_node.receiver.kind == "variable":
                # e.g. “self” or some local var
                # If “self” => we know it’s the class in which we’re located
                receiver_var = expr_node.receiver.var_name
                if receiver_var == "self" or receiver_var == "super":
                    # check if 'selector' is known in self or parent
                    self._check_instance_selector(defining_class, selector, arg_count, is_super=(receiver_var=="super"))
                else:
                    # In a dynamic language, we usually can’t know the type of that var at parse time.
                    # The IPP specs do want you to check if the “requested” method could exist on some class,
                    # but they do not require deep type inference. So often you simply ignore it 
                    # or do a partial check that it's not a built-in pseudo-var. 
                    # Alternatively, if you track “type” of each local var, do it here.
                    pass
            else:
                # e.g. a more complex expression as the receiver
                # same story: you can’t statically know. 
                pass

        else:
            # e.g. int literal, string literal, true/false/nil => nothing to check
            pass

    def _check_instance_selector(self, class_name, selector, arg_count, is_super=False):
        """
        Helper to confirm that a selector is found
        in class_name or its ancestors. If is_super=True, start searching
        directly in the parent of class_name. If not found or arity mismatch,
        raise.
        """

        current = class_name
        if is_super:
            # jump directly to the parent
            parent = self.known_classes[class_name]["parent"]
            if not parent:  
                raise Undefined_Reference(f"No parent found for '{class_name}' when using 'super'.")
            current = parent

        while current is not None:
            info = self.known_classes.get(current)
            if not info:
                # parent class is not recognized. 
                raise Undefined_Reference(f"Unknown parent class '{current}' in chain.")
            
            # Check if selector is in info["methods"]
            if selector in info["methods"]:
                needed = info["methods"][selector]
                
                if needed != arg_count:
                    raise ArityMismatch(f"Arity mismatch: method '{selector}' in '{info['name']}' "
                    f"requires {needed} args, got {arg_count}.")

                return  
            # go up to next parent
            current = info["parent"]

        # Method not found, 32 or 51??
        raise SemanticError(51, 
            f"Class '{class_name}' (and its parents) do not define method '{selector}'.")


################################################################################
###################           XML Generator             ##########################
################################################################################
import xml.etree.ElementTree as ET

class XMLGenerator:
    def __init__(self, ast):
        self.ast = ast

    def generate_xml(self) -> str:
        attrib = {"language": "SOL25"}
        root = ET.Element("program", attrib=attrib)

        for cls in self.ast.children:
            if isinstance(cls, ClassNode):
                class_el = ET.SubElement(root, "class", {"name": cls.value, "parent": cls.parent or "Object"})
                for method in cls.children:
                    if isinstance(method, MethodNode):
                        method_el = ET.SubElement(class_el, "method", {"selector": method.value})
                        block_el = self._block_to_xml(method.children)
                        if block_el is not None:
                            method_el.append(block_el)

        return self._to_pretty_xml(root)

    def _block_to_xml(self, block):
        if not block:
            return None

        block_el = ET.Element("block")

        if 'params' in block:
            for i, param in enumerate(block['params'], start=1):
                ET.SubElement(block_el, "parameter", {"order": str(i), "name": param.value})

        if 'body' in block:
            for i, stmt in enumerate(block['body'], start=1):
                assign_el = ET.SubElement(block_el, "assign", {"order": str(i)})
                var_el = ET.SubElement(assign_el, "var", {"name": stmt['target'].value})
                expr_el = ET.SubElement(assign_el, "expr")
                expr_el.append(self._expr_to_xml(stmt['value']))

        return block_el



    def _expr_to_xml(self, expr):
        if isinstance(expr, LiteralNode):
            return ET.Element("literal", {
                "class": "Literal",
                "value": str(expr.value)
            })
        elif isinstance(expr, IdentifierNode):
            return ET.Element("var", {"name": expr.value})
        elif isinstance(expr, ExpressionNode):
            send_el = ET.Element("send", {"selector": expr.value})
            for i, arg in enumerate(expr.children, start=1):
                arg_el = ET.SubElement(send_el, "arg", {"order": str(i)})
                expr_el = ET.SubElement(arg_el, "expr")
                expr_el.append(self._expr_to_xml(arg))
            return send_el
        else:
            return ET.Element("literal", {"class": "Nil", "value": "nil"})

    def _to_pretty_xml(self, elem):
        raw = ET.tostring(elem, encoding="unicode")
        # Pretty format using indentation
        lines = raw.splitlines()
        indent = 0
        result = []
        for line in lines:
            if line.startswith("</"):
                indent -= 2
            result.append(" " * indent + line)
            if line.startswith("<") and not line.startswith("</") and not line.endswith("/>"):
                indent += 2
        return "\n".join(result)



################################################################################
###################               Main                ##########################
################################################################################

def main():
    # Parse command-line arguments
    parse_args()
    
    # Read input from stdin
    input_code = sys.stdin.read()
    
    # Create and run the parser
    parser = Parser(input_code)
    parser.parse()

if __name__ == "__main__":
    main()

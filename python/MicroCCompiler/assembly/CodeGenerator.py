import sys
import os

from .CodeObject import CodeObject
from .InstructionList import InstructionList
from .instructions import *
from ..compiler import *
from ..ast import *
from ..ast.visitor.AbstractASTVisitor import AbstractASTVisitor

class CodeGenerator(AbstractASTVisitor):

  def __init__(self):
    self.intRegCount = 1 # Changed from 0 so t0 is never used, this way maybe we could use t0 for the constant 0 register
    self.floatRegCount = 1 
    self.intTempPrefix = 't'
    self.floatTempPrefix = 'f'
    self.numCtrlStructs = 0

    # Put code here for label counting



  def getIntRegCount(self):
    return self.intRegCount

  def getFloatRegCount(self):
    return self.floatRegCount

  # Generate code for Variables
  #
  # Create a code object that just holds a variable
  # Important: add a pointer from the code object to the symbol table entry so
  # we know how to generate code for it later (we'll need it to find the
  # address)
  #
  # Mark the code object as holding a variable, and also as an lval

  def postprocessVarNode(self, node: VarNode) -> CodeObject:
    ''' 
    Copy from PA8
    '''

    sym = node.getSymbol()
 
    co = CodeObject(sym)
    co.lval = True
    co.type = node.getType()
 
    return co



  
  def postprocessIntLitNode(self, node: IntLitNode) -> CodeObject:
    ''' 
    Copy from PA8
    '''

    co = CodeObject()

    temp = self.generateTemp(Scope.Type.INT)
    val = node.getVal()
    # LI t2, 5
    co.code.append(Li(temp, val))
    co.temp = temp
    co.lval = False
    co.type = node.getType()

    return co


  def postprocessFloatLitNode(self, node: FloatLitNode) -> CodeObject:
    ''' 
    Copy from PA8
    '''
    co = CodeObject()

    temp = self.generateTemp(Scope.Type.FLOAT)
    val = node.getVal()
    # LI t2, 5
    co.code.append(FImm(temp, val))
    co.temp = temp
    co.lval = False
    co.type = node.getType()

  
    return co
  

  def postprocessBinaryOpNode(self, node: BinaryOpNode, left: CodeObject, right: CodeObject) -> CodeObject:
    ''' 
    Copy from PA8
    '''
    co = CodeObject()
    newcode = CodeObject()

    #print("Left: ", left, "Left Type: ", left.type)
    #print("Right: ", right, "Right Type: ", right.type)
    #print("Optype: ", str(node.op))

    optype = str(node.op) # Get string corresponding to the operation (+, -, *, /)
    #Step 1: add code from left child
    
    #Step 1a: check if left child is an lval or rval; if lval, rvalify
    if left.lval == True:
      left = self.rvalify(left) # create new code object, fix this, this is bad?
      #print("Left type after rvalify:", left.type)
    co.code.extend(left.code)

    #Step 2: add code from right child

    if right.lval == True:
      right = self.rvalify(right)
    
    co.code.extend(right.code)
  

    # Get appropriate new temporary for result of operation
    if left.type == Scope.Type.INT:
      #print("Processing binop with INTs")
      newtemp = self.generateTemp(Scope.Type.INT)
      if optype == "OpType.ADD":
        newcode = Add(left.temp, right.temp, newtemp)
      elif optype == "OpType.SUB":
        newcode = Sub(left.temp, right.temp, newtemp)
      elif optype == "OpType.MUL":
        newcode = Mul(left.temp, right.temp, newtemp)
      elif optype == "OpType.DIV":
        newcode = Div(left.temp, right.temp, newtemp)


    elif left.type == Scope.Type.FLOAT:
      newtemp = self.generateTemp(Scope.Type.FLOAT)
      if optype == "OpType.ADD":
        newcode = FAdd(left.temp, right.temp, newtemp)
      elif optype == "OpType.SUB":
        newcode = FSub(left.temp, right.temp, newtemp)
      elif optype == "OpType.MUL":
        newcode = FMul(left.temp, right.temp, newtemp)
      elif optype == "OpType.DIV":
        newcode = FDiv(left.temp, right.temp, newtemp)


    #Step 4: update temp, lval etc., return code object


    co.code.append(newcode)
    co.lval = False
    co.temp = newtemp
    co.type = left.type
    #print(newcode)
    return co
	 



  def postprocessUnaryOpNode(self, node: UnaryOpNode, expr: CodeObject) -> CodeObject:
    ''' 
    Copy from PA8
    '''
    co = CodeObject()  # Step 0


    if expr.lval:
      expr = self.rvalify(expr)

    co.code.extend(expr.code) # Add in all the code required to get expr after rvalifying


    if expr.type == Scope.Type.INT:
      temp = self.generateTemp(Scope.Type.INT)
      co.code.append(Neg(src=expr.temp, dest=temp))
      

    elif expr.type == Scope.Type.FLOAT:
      temp = self.generateTemp(Scope.Type.FLOAT)
      co.code.append(FNeg(src=expr.temp, dest=temp))


    co.type = expr.type
    co.temp = temp
    co.lval = False 


    return co

  def postprocessAssignNode(self, node: AssignNode, left: CodeObject, right: CodeObject) -> CodeObject:
    ''' 
    Copy from PA8
    '''
    co = CodeObject()
 
    if right.lval:
      right = self.rvalify(right)
 
    co.code.extend(right.code)
 
    assert left.lval is True
 
    address = self.generateAddrFromVariable(left)
 
    if left.getSTE().isLocal():
     

      tempa = self.generateTemp(Scope.Type.INT)
      if left.type == Scope.Type.INT:
        co.code.append(Sw(right.temp, 'fp', address))
      elif left.type == Scope.Type.FLOAT:
        co.code.append(Fsw(right.temp, 'fp', address))
    else:
      

      tempa = self.generateTemp(Scope.Type.INT)
      co.code.append(La(tempa, address))
      if left.type == Scope.Type.INT:
        co.code.append(Sw(right.temp, tempa, '0'))
      elif left.type == Scope.Type.FLOAT:
        co.code.append(Fsw(right.temp, tempa, '0'))
 
    co.lval = False
    co.type = left.type
 
    return co

  def postprocessStatementListNode(self, node: StatementListNode, statements: list) -> CodeObject:
    co = CodeObject()

    for subcode in statements:
      co.code.extend(subcode.code)

    co.type = None
    return co

	 # Generate code for read
	 # 
	 # Step 0: create new code object
	 # Step 1: add code from VarNode (make sure it's an lval)
	 # Step 2: generate GetI instruction, storing into temp
	 # Step 3: generate store, to store temp in variable
	
  def postprocessReadNode(self, node: ReadNode, var: CodeObject) -> CodeObject:
    ''' 
    Copy from PA8
    '''
    co = CodeObject()
 
    assert(var.isVar())
 
    address = self.generateAddrFromVariable(var)
 
    if var.type is Scope.Type.INT:
      temp = self.generateTemp(Scope.Type.INT)
      co.code.append(GetI(temp))
      if var.getSTE().isLocal():
        co.code.append(Sw(temp, 'fp', address))
      else:
        temp2 = self.generateTemp(Scope.Type.INT)
        co.code.append(La(temp2, address))
        co.code.append(Sw(temp, temp2, '0'))
 
    elif var.type is Scope.Type.FLOAT:
      temp = self.generateTemp(Scope.Type.FLOAT)
      co.code.append(GetF(temp))
      if var.getSTE().isLocal():
        co.code.append(Fsw(temp, 'fp', address))
      else:
        temp2 = self.generateTemp(Scope.Type.INT)
        co.code.append(La(temp2, address))
        co.code.append(Fsw(temp, temp2, '0'))
 
    return co

	 

  def postprocessWriteNode(self, node: WriteNode, expr: CodeObject) -> CodeObject:
    ''' 
    Copy from PA8
    '''
    co = CodeObject()
 
    if expr.lval:
      if expr.type==Scope.Type.STRING:
        address= self.generateAddrFromVariable(expr)
        temp= self.generateTemp(Scope.Type.INT)
        co.code.append(La(temp,address))
        expr= CodeObject()
        expr.temp=temp
        expr.type=Scope.Type.STRING
        expr.lval=False
      else:
        expr = self.rvalify(expr)
 
    co.code.extend(expr.code)
 
    if expr.type == Scope.Type.INT:
      co.code.append(PutI(expr.temp))
 
    elif expr.type == Scope.Type.FLOAT:
      co.code.append(PutF(expr.temp))
 
    elif expr.type == Scope.Type.STRING:
      co.code.append(PutS(expr.temp))
 
    co.lval = False
    co.type = None
 
    return co
	




  def postprocessCondNode(self, node: CondNode, left: CodeObject, right: CodeObject) -> CodeObject:
    '''
    NEW:
    '''
 
    co = CodeObject()

    if left.lval:
        left = self.rvalify(left)
    co.code.extend(left.code)

    if right.lval:
        right = self.rvalify(right)
    co.code.extend(right.code)

    co.temp = left.temp
    co.temp2 = right.temp
    co.type = left.type
    co.lval = False

    if left.type == Scope.Type.FLOAT:
        rop = node.getOp()
        cmptmp = self.generateTemp(Scope.Type.INT)

        if rop == '>=':
            co.code.append(Fle(right.temp, left.temp, cmptmp))
        elif rop == '>':
            co.code.append(Flt(right.temp, left.temp, cmptmp))
        elif rop == '<=':
            co.code.append(Fle(left.temp, right.temp, cmptmp))
        elif rop == '<':
            co.code.append(Flt(left.temp, right.temp, cmptmp))
        elif rop == '==':
            co.code.append(Feq(left.temp, right.temp, cmptmp))
        elif rop == '!=':
            co.code.append(Feq(left.temp, right.temp, cmptmp))

        co.temp = cmptmp
        co.temp2 = None

    return co


  def postprocessWhileNode(self, node: WhileNode, cond: CodeObject, wlist:
  CodeObject) -> CodeObject:
    ''' 
    NEW
    '''
    self._incrnumCtrlStruct()
    labelnum = self._getnumCtrlStruct()
    co = CodeObject()
 
    loopLabel = self._generateLoopLabel(labelnum)
    doneLabel = self._generateDoneLabel(labelnum)
 
    co.code.append(Label(loopLabel))
    co.code.extend(cond.code)
 
    if cond.type == Scope.Type.INT:
      op = node.getCond().getOp()
 
      if op == '<':
        co.code.append(Blt(cond.temp, cond.temp2, doneLabel))
      elif op == '<=':
        co.code.append(Ble(cond.temp, cond.temp2, doneLabel))
      elif op == '>':
        co.code.append(Bgt(cond.temp, cond.temp2, doneLabel))
      elif op == '>=':
        co.code.append(Bge(cond.temp, cond.temp2, doneLabel))
      elif op == '==':
        co.code.append(Beq(cond.temp, cond.temp2, doneLabel))
      elif op == '!=':
        co.code.append(Bne(cond.temp, cond.temp2, doneLabel))
 
    else:
      op = node.getCond().getOp()
      if op == '!=':
        co.code.append(Beq(cond.temp, 'zero', doneLabel))
      else:
        co.code.append(Bne(cond.temp, 'zero', doneLabel))
 
    co.code.extend(wlist.code)
    co.code.append(J(loopLabel))
    co.code.append(Label(doneLabel))
 
    co.lval = False
    co.type = None
 
    return co
  


  def postprocessIfStatementNode(self, node: IfStatementNode, cond: CodeObject, tlist: CodeObject, elist: CodeObject) -> CodeObject:
    self._incrnumCtrlStruct()
    labelnum = self._getnumCtrlStruct()

    co = CodeObject()
    elseLabel = self._generateElseLabel(labelnum)
    doneLabel = self._generateDoneLabel(labelnum)

    co.code.extend(cond.code)

    if elist is not None:
        if cond.type == Scope.Type.INT:
            op = node.getCondExpr().getOp()
            if op == '<':
                co.code.append(Blt(cond.temp, cond.temp2, elseLabel))
            elif op == '<=':
                co.code.append(Ble(cond.temp, cond.temp2, elseLabel))
            elif op == '>':
                co.code.append(Bgt(cond.temp, cond.temp2, elseLabel))
            elif op == '>=':
                co.code.append(Bge(cond.temp, cond.temp2, elseLabel))
            elif op == '==':
                co.code.append(Beq(cond.temp, cond.temp2, elseLabel))
            elif op == '!=':
                co.code.append(Bne(cond.temp, cond.temp2, elseLabel))
            co.code.extend(tlist.code)
            co.code.append(J(doneLabel))
            co.code.append(Label(elseLabel))
            co.code.extend(elist.code)
        else:
            op = node.getCondExpr().getOp()
            if op == '!=':
                co.code.append(Bne(cond.temp, 'zero', elseLabel))
            else:
                co.code.append(Beq(cond.temp, 'zero', elseLabel))
            co.code.extend(tlist.code)
            co.code.append(J(doneLabel))
            co.code.append(Label(elseLabel))
            co.code.extend(elist.code)
    else:
        if cond.type == Scope.Type.INT:
            op = node.getCondExpr().getOp()
            if op == '<':
                co.code.append(Blt(cond.temp, cond.temp2, doneLabel))
            elif op == '<=':
                co.code.append(Ble(cond.temp, cond.temp2, doneLabel))
            elif op == '>':
                co.code.append(Bgt(cond.temp, cond.temp2, doneLabel))
            elif op == '>=':
                co.code.append(Bge(cond.temp, cond.temp2, doneLabel))
            elif op == '==':
                co.code.append(Beq(cond.temp, cond.temp2, doneLabel))
            elif op == '!=':
                co.code.append(Bne(cond.temp, cond.temp2, doneLabel))
            co.code.extend(tlist.code)
        else:
            op = node.getCondExpr().getOp()
            if op == '!=':
                co.code.append(Bne(cond.temp, 'zero', doneLabel))
            else:
                co.code.append(Beq(cond.temp, 'zero', doneLabel))
            co.code.extend(tlist.code)

    co.code.append(Label(doneLabel))
    co.lval = False
    co.type = None
    return co






  def postprocessReturnNode(self, node: ReturnNode, retExpr: CodeObject) -> CodeObject:
    ''' 
    Copy from PA8
    '''
    co = CodeObject()


    if retExpr.lval is True:
      retExpr = self.rvalify(retExpr)

    co.code.extend(retExpr.code)
    co.code.append(Halt())
    co.type = None

  
    return co

  
  def generateTemp(self, t: Scope.Type) -> str:
    if t == Scope.Type.INT:
      s = self.intTempPrefix + str(self.intRegCount)
      self.intRegCount += 1
      return s
    elif t == Scope.Type.FLOAT:
      s = self.floatTempPrefix + str(self.floatRegCount)
      self.floatRegCount += 1
      return s
    else:
      raise Exception("Generating temp for bad type")

  
  




  def rvalify(self, lco : CodeObject) -> CodeObject:
    '''
    Copy from PA8
    '''

    assert(lco.lval is True)
    assert(lco.isVar() is True)
 
    co = CodeObject()
    address = self.generateAddrFromVariable(lco)
    temp=None
 
    if lco.getSTE().isLocal():
 
      if lco.type == Scope.Type.INT:
        temp = self.generateTemp(Scope.Type.INT)
        co.code.append(Lw(temp, 'fp', address))
      elif lco.type == Scope.Type.FLOAT:
        temp = self.generateTemp(Scope.Type.FLOAT)
        co.code.append(Flw(temp, 'fp', address))
      else:
        raise Exception("wrong rval type")



    else:

      temp1 = self.generateTemp(Scope.Type.INT)
      co.code.append(La(temp1, address))
      if lco.type == Scope.Type.INT:
        temp = self.generateTemp(Scope.Type.INT)
        co.code.append(Lw(temp, temp1, '0'))
      elif lco.type == Scope.Type.FLOAT:
        temp = self.generateTemp(Scope.Type.FLOAT)
        co.code.append(Flw(temp, temp1, '0'))
      else:

        raise Exception("wrong rval type")
 
    co.type = lco.type
    co.lval = False
    co.temp = temp
 
    return co
    
  def generateAddrFromVariable(self, lco: CodeObject) -> str:
    
    ''' 
    Copy from PA8
    Don't use the exact same thing as in PA8...use this to get addresses
    symbol = lco.getSTE()
    address = symbol.addressToString()
    Otherwise the hex addresses for globals will get mangled
    '''

    assert(lco.isVar() is True)

    symbol = lco.getSTE()
    address = symbol.addressToString()




    return address
  


# Here we should define functions that generate labels for conditionals and loops

  def _incrnumCtrlStruct(self):
    self.numCtrlStructs += 1

  def _getnumCtrlStruct(self) -> int:
    return self.numCtrlStructs
  
  def _generateThenLabel(self, num: int) -> str:
    return "then"+str(num)

  def _generateElseLabel(self, num: int) -> str:
    return "else"+str(num)

  def _generateLoopLabel(self, num: int) -> str:
    return "loop"+str(num)

  def _generateDoneLabel(self, num: int) -> str:
    return "done"+str(num)
  
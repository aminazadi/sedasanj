---
title: FreePBX Open Source - Throwing Exceptions
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584799/FreePBX+Open+Source+-+Throwing+Exceptions
system: freepbx
component: FreePBX Open Source - FreePBX Internals
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Where appropriate Exceptions should NOT be generic. For a conditional catch a code should also be provided

## PHP built in Exceptions

- BadFunctionCallException
- BadMethodCallException
- DomainException
- InvalidArgumentException
- LengthException
- LogicException
- OutOfBoundsException
- OutOfRangeException
- OverflowException
- RangeException
- RuntimeException
- UnderflowException
- UnexpectedValueException
- Exception
- ErrorException
- Error
- ArgumentCountError
- ArithmeticError
- AssertionError
- DivisionByZeroError
- ParseError
- TypeError

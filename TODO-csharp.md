# TODO: C# rules not yet in the registry

Work list for widening coverage. Nothing here is mapped, so these diagnostics are recorded with the severity their tool gave them and have no explanation, which is safe but unhelpful. Add them as rules (grouped by concept, in original wording, see README.md), regenerate the bundle, and delete the lines you finish.

Counts were taken on 2026-12-06 from the installed .NET SDK 11.0.100: the compiler ships 340 warnings and the .NET analyzer package 330 rules.

## 1. C# compiler warnings (`CSxxxx`)

268 of 340 are still unmapped (72 are covered). Every id below comes from the compiler's own error-code table; the name after it is the compiler's internal name and only a hint to what it is about, so read the real diagnostic text before writing the rule. Group related ones under one rule, as the nullability and equality rules do.

Errors (`ERR_`, 1,653 of them) are out of scope: an error stops the build, so it never reaches a quality gate.

Suggested groups to start with: unused or unassigned members, unreachable or redundant code, nullability, async misuse, XML documentation, obsolete use, pattern matching and switch coverage, struct and record design, `unsafe` and interop, attributes and metadata.

- [ ] `CS0028` invalid main sig
- [ ] `CS0078` lowercase ell suffix
- [ ] `CS0109` new not required
- [ ] `CS0197` by ref non agile field
- [ ] `CS0251` negative array index
- [ ] `CS0278` pattern is ambiguous
- [ ] `CS0279` pattern not public or not instance
- [ ] `CS0280` pattern bad signature
- [ ] `CS0282` sequential on partial class
- [ ] `CS0402` main cant be generic
- [ ] `CS0419` ambiguous xmlreference
- [ ] `CS0420` volatile by ref
- [ ] `CS0435` same full name this ns agg
- [ ] `CS0436` same full name this agg agg
- [ ] `CS0437` same full name this agg ns
- [ ] `CS0440` global alias defn
- [ ] `CS0458` always null
- [ ] `CS0464` cmp always false
- [ ] `CS0465` finalize method
- [ ] `CS0469` goto case should convert
- [ ] `CS0473` explicit impl collision
- [ ] `CS0626` extern method no implementation
- [ ] `CS0628` protected in sealed
- [ ] `CS0652` vacuous integral comp
- [ ] `CS0657` attribute location on bad declaration
- [ ] `CS0658` invalid attribute location
- [ ] `CS0672` non obsolete overriding obsolete
- [ ] `CS0684` co class without com import
- [ ] `CS0728` assignment to lock or dispose
- [ ] `CS0809` obsolete overriding non obsolete
- [ ] `CS0811` debug full name too long
- [ ] `CS0824` extern ctor no implementation
- [ ] `CS1058` unreachable general catch
- [ ] `CS1062` deprecated collection init add str
- [ ] `CS1064` deprecated collection init add
- [ ] `CS1066` default value for unconsumed location
- [ ] `CS1072` identifier or numeric literal expected
- [ ] `CS1522` empty switch
- [ ] `CS1570` xmlparse error
- [ ] `CS1571` duplicate param tag
- [ ] `CS1580` bad xmlref param type
- [ ] `CS1581` bad xmlref return type
- [ ] `CS1584` bad xmlref syntax
- [ ] `CS1589` failed include
- [ ] `CS1590` invalid include
- [ ] `CS1592` xmlparse include error
- [ ] `CS1607` alink warn
- [ ] `CS1616` cmd option conflicts source
- [ ] `CS1633` illegal pragma
- [ ] `CS1634` illegal ppwarning
- [ ] `CS1635` bad restore number
- [ ] `CS1645` non ecmafeature
- [ ] `CS1658` error override
- [ ] `CS1668` invalid search path dir
- [ ] `CS1685` multiple predef types
- [ ] `CS1687` too many lines for debugger
- [ ] `CS1690` call on non agile field
- [ ] `CS1692` invalid number
- [ ] `CS1695` illegal ppchecksum
- [ ] `CS1696` end of ppline expected
- [ ] `CS1697` conflicting checksum
- [ ] `CS1700` invalid assembly name
- [ ] `CS1701` unify reference maj min
- [ ] `CS1702` unify reference bld rev
- [ ] `CS1710` duplicate type param tag
- [ ] `CS1711` unmatched type param tag
- [ ] `CS1712` missing type param tag
- [ ] `CS1720` dot on default
- [ ] `CS1723` bad xmlref type var
- [ ] `CS1734` unmatched param ref tag
- [ ] `CS1735` unmatched type param ref tag
- [ ] `CS1762` referenced assembly references linked pia
- [ ] `CS1927` cant have manifest for module
- [ ] `CS1956` multiple runtime implementation matches
- [ ] `CS1957` multiple runtime override matches
- [ ] `CS1974` dynamic dispatch to conditional method
- [ ] `CS1981` is dynamic is confusing
- [ ] `CS2002` file already included
- [ ] `CS2008` no sources
- [ ] `CS2023` no config not on command line
- [ ] `CS2029` define identifier required
- [ ] `CS2038` bad uilang
- [ ] `CS3000` cls no var args
- [ ] `CS3001` cls bad arg type
- [ ] `CS3002` cls bad return type
- [ ] `CS3003` cls bad field prop type
- [ ] `CS3005` cls bad identifier case
- [ ] `CS3006` cls overload ref out
- [ ] `CS3007` cls overload unnamed
- [ ] `CS3008` cls bad identifier
- [ ] `CS3009` cls bad base
- [ ] `CS3010` cls bad interface member
- [ ] `CS3011` cls no abstract members
- [ ] `CS3012` cls not on modules
- [ ] `CS3013` cls module missing cls
- [ ] `CS3014` cls assembly not cls
- [ ] `CS3015` cls bad attribute type
- [ ] `CS3016` cls array argument to attribute
- [ ] `CS3017` cls not on modules2
- [ ] `CS3018` cls illegal true in false
- [ ] `CS3019` cls meaningless on private type
- [ ] `CS3021` cls assembly not cls2
- [ ] `CS3022` cls meaningless on param
- [ ] `CS3023` cls meaningless on return
- [ ] `CS3024` cls bad type var
- [ ] `CS3026` cls volatile field
- [ ] `CS3027` cls bad interface
- [ ] `CS4024` caller line number param for unconsumed location
- [ ] `CS4025` caller file path param for unconsumed location
- [ ] `CS4026` caller member name param for unconsumed location
- [ ] `CS7022` main ignored
- [ ] `CS7023` static in as or is
- [ ] `CS7033` delay sign but no key
- [ ] `CS7035` invalid version format
- [ ] `CS7080` caller file path preferred over caller member name
- [ ] `CS7081` caller line number preferred over caller member name
- [ ] `CS7082` caller line number preferred over caller file path
- [ ] `CS7090` assembly attribute from module is overridden
- [ ] `CS7095` filter is constant true
- [ ] `CS8001` unimplemented command line switch
- [ ] `CS8002` referenced assembly does not have strong name
- [ ] `CS8009` ref culture mismatch
- [ ] `CS8012` conflicting machine assembly
- [ ] `CS8018` unqualified nested type in cref
- [ ] `CS8021` no runtime metadata version
- [ ] `CS8029` pdb local name too long
- [ ] `CS8032` analyzer cannot be created
- [ ] `CS8033` no analyzer in assembly
- [ ] `CS8034` unable to load analyzer
- [ ] `CS8094` alignment magnitude
- [ ] `CS8105` attribute ignored when public signing
- [ ] `CS8123` tuple literal name mismatch
- [ ] `CS8305` windows experimental
- [ ] `CS8359` filter is constant false
- [ ] `CS8360` filter is constant false redundant try catch
- [ ] `CS8371` attributes on backing fields not available
- [ ] `CS8383` tuple binop literal name mismatch
- [ ] `CS8387` type parameter same as outer method type parameter
- [ ] `CS8424` unconsumed enumerator cancellation attribute usage
- [ ] `CS8425` undecorated cancellation token parameter
- [ ] `CS8500` managed addr
- [ ] `CS8512` case constant named underscore
- [ ] `CS8513` is type named underscore
- [ ] `CS8519` given expression never matches pattern
- [ ] `CS8520` given expression always matches constant
- [ ] `CS8597` throw possible null
- [ ] `CS8608` nullability mismatch in type on override
- [ ] `CS8609` nullability mismatch in return type on override
- [ ] `CS8624` nullability mismatch in argument for output
- [ ] `CS8631` nullability mismatch in type parameter constraint
- [ ] `CS8632` missing non null types context for annotation
- [ ] `CS8633` nullability mismatch in constraints on implicit implementation
- [ ] `CS8634` nullability mismatch in type parameter reference type constraint
- [ ] `CS8643` nullability mismatch in explicitly implemented interface
- [ ] `CS8644` nullability mismatch in interface implemented by base
- [ ] `CS8645` duplicate interface with nullability mismatch in base list
- [ ] `CS8655` switch expression not exhaustive for null
- [ ] `CS8656` implicit copy in read only member
- [ ] `CS8667` nullability mismatch in constraints on partial implementation
- [ ] `CS8669` missing non null types context for annotation in generated code
- [ ] `CS8670` null reference initializer
- [ ] `CS8766` top level nullability mismatch in return type on implicit implementation
- [ ] `CS8775` member not null when
- [ ] `CS8778` const out of range checked
- [ ] `CS8784` generator failed during initialization
- [ ] `CS8785` generator failed during generation
- [ ] `CS8793` given expression always matches pattern
- [ ] `CS8794` is pattern always
- [ ] `CS8819` nullability mismatch in return type on partial
- [ ] `CS8824` parameter not null if not null
- [ ] `CS8825` return not null if not null
- [ ] `CS8826` partial method type difference
- [ ] `CS8846` switch expression not exhaustive with when
- [ ] `CS8847` switch expression not exhaustive for null with when
- [ ] `CS8848` precedence inversion
- [ ] `CS8850` analyzer references framework
- [ ] `CS8851` record equals without get hash code
- [ ] `CS8860` record named disallowed
- [ ] `CS8880` unassigned this auto property unsupported version
- [ ] `CS8881` unassigned this unsupported version
- [ ] `CS8882` param unassigned
- [ ] `CS8883` use def violation property
- [ ] `CS8884` use def violation field
- [ ] `CS8885` use def violation this unsupported version
- [ ] `CS8886` use def violation out
- [ ] `CS8887` use def violation
- [ ] `CS8892` sync and async entry points
- [ ] `CS8897` parameter is static class
- [ ] `CS8898` return type is static class
- [ ] `CS8907` unread record parameter
- [ ] `CS8909` do not compare function pointers
- [ ] `CS8947` parameter occurs after interpolated string handler parameter
- [ ] `CS8960` caller line number preferred over caller argument expression
- [ ] `CS8961` caller file path preferred over caller argument expression
- [ ] `CS8962` caller member name preferred over caller argument expression
- [ ] `CS8963` caller argument expression attribute has invalid parameter name
- [ ] `CS8965` caller argument expression attribute self referential
- [ ] `CS8966` caller argument expression param for unconsumed location
- [ ] `CS8971` interpolated string handler argument attribute ignored on lambda parameters
- [ ] `CS8973` compile time checked overflow
- [ ] `CS8974` meth grp to non del
- [ ] `CS8981` lower case type name
- [ ] `CS9016` use def violation property unsupported version
- [ ] `CS9017` use def violation field unsupported version
- [ ] `CS9018` use def violation property supported version
- [ ] `CS9019` use def violation field supported version
- [ ] `CS9020` use def violation this supported version
- [ ] `CS9021` unassigned this auto property supported version
- [ ] `CS9022` unassigned this supported version
- [ ] `CS9042` obsolete members should not be required
- [ ] `CS9057` analyzer references newer compiler
- [ ] `CS9067` duplicate analyzer reference
- [ ] `CS9073` scoped mismatch in parameter of target
- [ ] `CS9074` scoped mismatch in parameter of override or implementation
- [ ] `CS9080` escape variable
- [ ] `CS9081` escape stack alloc
- [ ] `CS9082` ref return nonreturnable local
- [ ] `CS9083` ref return nonreturnable local2
- [ ] `CS9084` ref return struct this
- [ ] `CS9085` ref assign narrower
- [ ] `CS9086` mismatched ref escape in ternary
- [ ] `CS9087` ref return parameter
- [ ] `CS9088` ref return scoped parameter
- [ ] `CS9089` ref return parameter2
- [ ] `CS9090` ref return scoped parameter2
- [ ] `CS9091` ref return local
- [ ] `CS9092` ref return local2
- [ ] `CS9093` ref assign return only
- [ ] `CS9094` ref return only parameter
- [ ] `CS9095` ref return only parameter2
- [ ] `CS9097` ref assign val escape wider
- [ ] `CS9099` optional param value mismatch
- [ ] `CS9100` params array in lambda only
- [ ] `CS9107` captured primary constructor parameter passed to base
- [ ] `CS9113` unread primary constructor parameter
- [ ] `CS9123` address of in async
- [ ] `CS9124` captured primary constructor parameter in field initializer
- [ ] `CS9125` by val array size const required
- [ ] `CS9154` interceptor signature mismatch
- [ ] `CS9158` nullability mismatch in return type on interceptor
- [ ] `CS9159` nullability mismatch in parameter type on interceptor
- [ ] `CS9179` primary constructor parameter is shadowed and not passed to base
- [ ] `CS9181` inline array indexer not used
- [ ] `CS9182` inline array slice not used
- [ ] `CS9183` inline array conversion operator not used
- [ ] `CS9184` inline array not supported by language
- [ ] `CS9191` bad arg ref
- [ ] `CS9192` arg expected ref or in
- [ ] `CS9193` ref readonly not variable
- [ ] `CS9195` arg expected in
- [ ] `CS9196` overriding different refness
- [ ] `CS9197` hiding different refness
- [ ] `CS9198` target different refness
- [ ] `CS9200` ref readonly parameter default value
- [ ] `CS9201` use def violation ref field
- [ ] `CS9204` experimental
- [ ] `CS9208` collection expression ref struct may allocate
- [ ] `CS9209` collection expression ref struct spread may allocate
- [ ] `CS9216` converting lock
- [ ] `CS9256` partial member signature difference
- [ ] `CS9258` field is ambiguous
- [ ] `CS9264` uninitialized non nullable backing field
- [ ] `CS9265` unassigned internal ref field
- [ ] `CS9266` accessor does not use backing field
- [ ] `CS9268` experimental with message
- [ ] `CS9269` unscoped ref attribute old rules
- [ ] `CS9270` intercepts location attribute unsupported signature
- [ ] `CS9336` redundant pattern

## 2. Analyzer rules left out on purpose

- [ ] `CA2266` and `SYSLIB1090`: present in the analyzer catalogue, but their meaning was not certain when the rest were written. Read the diagnostic, then add them to the matching rule or a new one.

## 2b. Mapped, but not found in the compiler's table: verify

These ids are already used by rules but do not appear among the 340 warnings of SDK 11.0.100's compiler, so they were not confirmed. They may have moved (a compiler-side diagnostic can be reported by another component), been renumbered, or been remembered wrongly. Check each against a real build's output; keep it if it appears, remove it from the rule if not.

- [ ] `CS1998` (in DSO-CS-0108 "Async method never awaits")
- [ ] `CS8606` (in DSO-CS-0005 "Null used where a non-null value is required")

## 3. Other analyzer packs (licences already cleared in `docs/licensing.md` of the platform repository)

Each needs two things: the pack running in the analysis pipeline (platform work), and its diagnostics mapped here. Count each pack's rules from its own catalogue before mapping, as was done for the Microsoft analyzers, and add its tool name under the `roslyn` tool (they all report through the C# compiler) so ids stay unique.

- [x] Roslynator analyzers (Apache-2.0): warning-level diagnostics mapped in 0.4.0; its many Info-level suggestions are not reported by the platform and not mapped
- [x] Meziantou.Analyzer (MIT): warning and error-level diagnostics mapped in 0.4.0; the rest are Info-level, or Blazor, logging and banned-API rules that need configuration
- [x] IDisposableAnalyzers (MIT): mapped in 0.4.0 except IDISP014 and IDISP027 onward, which the pack lists as Info or Hidden
- [x] AsyncFixer (Apache-2.0): all six mapped in 0.4.0
- [x] Microsoft.VisualStudio.Threading.Analyzers (MIT): warning-level diagnostics mapped in 0.4.0
- [ ] StyleCop.Analyzers (MIT; style only, decide whether style belongs in a quality gate at all)
- [ ] ErrorProne.NET (MIT; confirm the package licence file first)

## 4. Not allowed, so never to be added

SonarAnalyzer.CSharp and SonarLint (Sonar Source-Available licence forbids a competing product), and the Semgrep rule registry. See the platform repository's `docs/licensing.md`.

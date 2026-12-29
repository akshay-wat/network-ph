# Bağımlılığı bu proje ortamına kur; genel Julia ortamını değiştirme.
using Pkg
Pkg.activate(@__DIR__)
Pkg.instantiate()
Pkg.precompile()

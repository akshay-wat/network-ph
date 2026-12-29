# Matrisler: kenar giriş yoğunluğu; hesaplar F₂ üzerinde yapılır.
using DelimitedFiles, Eirene

directory, count = ARGS[1], parse(Int, ARGS[2])
for k in 0:count-1
    matrix = readdlm(joinpath(directory, "$k.csv"), ',', Float64)
    result = eirene(matrix, model="vr", maxdim=1, record="cyclerep")
    for d in 0:1
        writedlm(joinpath(directory, "$(k)_h$d.csv"), barcode(result, dim=d), ',')
    end
    bars = barcode(result, dim=1)
    # İlk örneğin en uzun ömürlü sınıfını görselleştirmek için dışa aktar.
    edges = isempty(bars) ? zeros(Int, 0, 2) :
        permutedims(classrep(result, dim=1, class=argmax(bars[:, 2] - bars[:, 1])))
    writedlm(joinpath(directory, "$(k)_cycle.csv"), edges, ',')
end
write(joinpath(directory, "version.txt"), "Julia $(VERSION); Eirene $(pkgversion(Eirene))")

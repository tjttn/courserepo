//script.js
function savePDF() {
    window.print();
}

document.addEventListener("change", function () {
    let boxes = document.querySelectorAll(".chk");
    let checked = document.querySelectorAll(".chk:checked").length;

    let title = document.getElementById("title");
    let addBtn = document.getElementById("addBtn");
    let bar = document.getElementById("selectedBar");
    let count = document.getElementById("count");

    if (!title) return;

    if (checked > 0) {
        title.style.display = "none";
        addBtn.style.display = "none";
        bar.style.display = "block";
        count.innerText = checked;
    } else {
        title.style.display = "block";
        addBtn.style.display = "inline";
        bar.style.display = "none";
    }
});

function deleteSelected() {
    let checked = document.querySelectorAll(".chk:checked");

    if (checked.length === 0) return;

    if (!confirm("Да, удалить!")) return;

    let values = [];
    checked.forEach(c => values.push(c.value));

    let form = document.createElement("form");
    form.method = "post";
    form.action = "/parking_delete";

    values.forEach(v => {
        let inp = document.createElement("input");
        inp.type = "hidden";
        inp.name = "adress";
        inp.value = v;
        form.appendChild(inp);
    });

    document.body.appendChild(form);
    form.submit();
}
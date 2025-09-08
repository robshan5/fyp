function displayProfile(id){
    const divID = "profile-".concat(id)
    var div = document.getElementById(divID);

    document.querySelectorAll('.profile').forEach(profile => {
        profile.classList.add('hidden');
    })

    div.classList.remove('hidden');
}


// Supervisor chart (stacked bar: accepted + pending)
const supCtx = document.getElementById('supChart');
new Chart(supCtx, {
    type: 'bar',
    data: {
        labels: supName,
        datasets: [
            { label: 'Max Accepting', data: supMax, borderWidth: 1 },
            { label: 'Accepted', data: supAccepted, borderWidth: 1 },
            { label: 'Rejected', data: supRejected, borderWidth: 1 },
            { label: 'Pending', data: supPending, borderWidth: 1 },
        ]
    },
    options: {
        indexAxis: 'y',
        responsive: true,
        interaction: {
            mode: 'index',
            axis: 'y',
            intersect: false,
        },

        plugins: {
            legend: { position: 'top' },
            tooltip: { mode: 'index', intersect: false }
        },
        scales: {
            x: {
                position: 'top',
                stacked: false
            },
            y: {
                stacked: false,
                beginAtZero: true,
                ticks: { precision: 0 }
            }
        }
    }
});

//function for alerting the admin before they delete all students from the db
function showAlert() {
    if (confirm("You will delete all students in the database along with all of their requests.")) {
        // User clicked OK
        if (confirm("Are you sure?")) {
            fetch('delete_all', {
                    method: 'POST'
                }
            )
            alert("All students deleted");
        }
    } 
}

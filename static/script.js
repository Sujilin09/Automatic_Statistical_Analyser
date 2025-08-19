function showInputs() {
    // const task = document.getElementById("task").value;
    // const container = document.getElementById("input-fields");

    // const columnList = document.querySelector('input[name="columns"]').value.split(',');

    // container.innerHTML = ""; // clear previous

    const task = document.getElementById("task").value;
    const container = document.getElementById("input-fields");

    const numericColumns = columnList.filter(col => columnTypes[col] === "number");
    const categoricalColumns = columnList.filter(col => columnTypes[col] === "object");

    container.innerHTML = ""; // Clear previous

    

    // if (task === "simple_regression") {
    //     container.innerHTML += `<label>Input Column:</label><br>
    //         <select name="input_column" required>
    //             ${columnList.map(col => `<option value="${col}">${col}</option>`).join('')}
    //         </select><br><br>`;

    //     container.innerHTML += `<label>Output Column:</label><br>
    //         <select name="output_column" required>
    //             ${columnList.map(col => `<option value="${col}">${col}</option>`).join('')}
    //         </select><br><br>`;
    if (task === "simple_regression") {
        if (numericColumns.length < 2) {
            container.innerHTML = "<p style='color:red;'>Need at least 2 numeric columns for regression.</p>";
            return;
        }

        container.innerHTML += `<label>Input Column:</label><br>
            <select name="input_column" required>
                ${numericColumns.map(col => `<option value="${col}">${col}</option>`).join('')}
            </select><br><br>`;

        container.innerHTML += `<label>Output Column:</label><br>
            <select name="output_column" required>
                ${numericColumns.map(col => `<option value="${col}">${col}</option>`).join('')}
            </select><br><br>`;
    } else if (task === "multiple_regression") {
        container.innerHTML += `<label>Output Column:</label><br>
            <select name="output_column" required>
                ${columnList.map(col => `<option value="${col}">${col}</option>`).join('')}
            </select><br><br>`;

        container.innerHTML += `<label>Input Columns (use Ctrl+Click to select multiple):</label><br>
            <select name="input_columns" multiple size="5" required>
                ${columnList.map(col => `<option value="${col}">${col}</option>`).join('')}
            </select><br><br>`;
    } else if (task === "one_sample_t_test") {
    container.innerHTML += `<label>Numeric Column (Sample Data):</label><br>
        <select name="numeric_column" required>
            ${columnList.map(col => `<option value="${col}">${col}</option>`).join('')}
        </select><br><br>`;

    container.innerHTML += `<label>Population Mean (μ):</label><br>
        <input type="number" step="any" name="population_mean" required><br><br>`;
    } else if (task === "hypothesis") {
        container.innerHTML += `<label>Select Column for Hypothesis Testing:</label><br>
            <select name="column" required>
                ${columnList.map(col => `<option value="${col}">${col}</option>`).join('')}
            </select><br><br>`;
    }
}

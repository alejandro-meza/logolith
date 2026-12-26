use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use std::collections::HashSet;

#[pyfunction]
fn glyphs<'a>(
    data: &'a str,
    start: usize,
    height: usize,
    wanted: HashSet<u32>,
) -> PyResult<Vec<(u32, Vec<&'a str>)>> {
    let incomplete = || PyValueError::new_err("Incomplete glyph");
    if height == 0 || height > data.len() {
        return Err(incomplete());
    }
    let mut rows = data.lines().skip(start).peekable();
    let mut selected = Vec::new();
    let mut read = |rows: &mut std::iter::Peekable<std::iter::Skip<std::str::Lines<'a>>>,
                    code|
     -> PyResult<()> {
        if wanted.contains(&code) {
            let glyph: Vec<_> = rows.by_ref().take(height).collect();
            if glyph.len() != height {
                return Err(incomplete());
            }
            selected.push((code, glyph));
        } else {
            rows.nth(height - 1).ok_or_else(incomplete)?;
        }
        Ok(())
    };
    for code in 32..127 {
        read(&mut rows, code)?;
    }
    if wanted.iter().all(|code| (32..127).contains(code)) {
        return Ok(selected);
    }
    if rows.peek().is_some() {
        for code in "ÄÖÜäöüß".chars() {
            read(&mut rows, code as u32)?;
        }
    }
    while let Some(line) = rows.next() {
        let tag = line.trim().split(' ').next().unwrap_or_default();
        if let Some(hex) = tag.strip_prefix("0x").or_else(|| tag.strip_prefix("0X")) {
            read(
                &mut rows,
                u32::from_str_radix(hex, 16).map_err(|_| incomplete())?,
            )?;
        }
    }
    Ok(selected)
}

#[pymodule]
fn _logolith_glyphs(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(glyphs, m)?)
}

 = Get-Content docker-compose.yml
 = False
 = New-Object System.Collections.Generic.List[string]
foreach ( in ) {
    .Add()
    if (-not  -and .Trim() -eq '-  8501:8501') {
        .Add('      - 8502:8502')
         = True
    }
}
if (-not ) {
    throw 'port line not found'
}
Set-Content docker-compose.yml -Value

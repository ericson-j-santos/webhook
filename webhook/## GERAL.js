## GERAL 

// Rode no site da sua lista (mesmo tenant/site). Ajuste o título da lista.
const web = _spPageContextInfo.webAbsoluteUrl;
fetch(`${web}/_api/web/lists/GetByTitle('lista_teste')/items?$top=5`, {
  headers: { 'Accept': 'application/json;odata=nometadata' }
})
  .then(r => r.ok ? r.json() : Promise.reject(r.status))
  .then(d => console.table(d.value.map(({Id, Title}) => ({Id, Title}))))
  .catch(err => console.error('Falha:', err));
Promise {<pending>}
VM1187:7 
(índice)
Id
Title
0	1	null
1	2	'fszfs'
2	3	'teste3'
Array(3)
0
: 
{Id: 1, Title: null}
1
: 
{Id: 2, Title: 'fszfs'}
2
: 
{Id: 3, Title: 'teste3'}
length
: 
3
[[Prototype]]
: 
Array(0)
spartanlistpostpltworker.js:7 Fetch terminou o carregamento: POST "https://tieri659.sharepoint.com/sites/tieri/_api/SP.RecentListCollection.UpdateRecentLists".
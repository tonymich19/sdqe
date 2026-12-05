// GERADO por frontend/scripts/gerar-contrato.mjs a partir de docs/schemas/indicators.v1.schema.json
// schema $id sdqe/indicators/1.0 · sha256 e33b093404a18873ee53b4e8aca247139517bf1fd0d1a1ef3a11523c4cb53951
// Não edite à mão: rode `npm run gerar`.
"use strict";
export const validate = validate20;
export default validate20;
const schema31 = {"$defs":{"ArtifactRef":{"additionalProperties":false,"properties":{"id":{"description":"<run_id>/<kind>","title":"Id","type":"string"},"run_id":{"title":"Run Id","type":"string"},"kind":{"title":"Kind","type":"string"},"path":{"title":"Path","type":"string"},"sha256":{"title":"Sha256","type":"string"}},"required":["id","run_id","kind","path","sha256"],"title":"ArtifactRef","type":"object"},"Attempt":{"additionalProperties":false,"properties":{"indicator":{"title":"Indicator","type":"string"},"run_id":{"title":"Run Id","type":"string"}},"required":["indicator","run_id"],"title":"Attempt","type":"object"},"Bounds":{"additionalProperties":false,"properties":{"low":{"title":"Low","type":"number"},"high":{"title":"High","type":"number"}},"required":["low","high"],"title":"Bounds","type":"object"},"Complementary":{"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"artifact":{"title":"Artifact","type":"string"},"purpose":{"title":"Purpose","type":"string"},"hashes_checked":{"items":{"type":"string"},"title":"Hashes Checked","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["run_id","artifact","purpose","hashes_checked"],"title":"Complementary","type":"object"},"Completeness":{"additionalProperties":false,"properties":{"complete":{"title":"Complete","type":"boolean"},"missing":{"items":{"type":"string"},"title":"Missing","type":"array"},"incomplete":{"items":{"type":"string"},"title":"Incomplete","type":"array"},"invalid":{"items":{"type":"string"},"title":"Invalid","type":"array"}},"required":["complete","missing","incomplete","invalid"],"title":"Completeness","type":"object"},"CriticalRecord":{"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"finished_at":{"anyOf":[{"type":"string"},{"type":"null"}],"title":"Finished At"},"items":{"items":{"type":"string"},"title":"Items","type":"array"},"resolved":{"title":"Resolved","type":"boolean"},"resolution":{"anyOf":[{"$ref":"#/$defs/Resolution"},{"type":"null"}],"default":null}},"required":["run_id","finished_at","items","resolved"],"title":"CriticalRecord","type":"object"},"Evidence":{"additionalProperties":false,"properties":{"id":{"title":"Id","type":"string"},"artifact":{"title":"Artifact","type":"string"},"pointer":{"title":"Pointer","type":"string"},"line":{"anyOf":[{"type":"integer"},{"type":"null"}],"default":null,"title":"Line"},"excerpt":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Excerpt"}},"required":["id","artifact","pointer"],"title":"Evidence","type":"object"},"GateReason":{"additionalProperties":false,"description":"Um motivo do Quality Gate: o que fez a execução não ser aprovada.","properties":{"code":{"title":"Code","type":"string"},"artifact":{"anyOf":[{"type":"string"},{"type":"null"}],"description":"artefato da execução de onde vem o motivo","title":"Artifact"},"items":{"description":"critérios, requisitos, regras, testes ou etapas","items":{"type":"string"},"title":"Items","type":"array"}},"required":["code","artifact","items"],"title":"GateReason","type":"object"},"Generator":{"additionalProperties":false,"properties":{"name":{"const":"sdqe","default":"sdqe","title":"Name","type":"string"},"version":{"title":"Version","type":"string"}},"required":["version"],"title":"Generator","type":"object"},"Indicator":{"additionalProperties":false,"properties":{"id":{"title":"Id","type":"string"},"label":{"title":"Label","type":"string"},"classification":{"anyOf":[{"enum":["adequado","atencao","critico"],"type":"string"},{"type":"null"}],"title":"Classification"},"availability":{"enum":["disponivel","ausente","incompleto","invalido","nao_aplicavel"],"title":"Availability","type":"string"},"availability_reason":{"anyOf":[{"$ref":"#/$defs/Reason"},{"type":"null"}],"default":null},"freshness":{"anyOf":[{"enum":["atual","desatualizado"],"type":"string"},{"type":"null"}],"title":"Freshness"},"required_inputs":{"items":{"type":"string"},"title":"Required Inputs","type":"array"},"mismatched_inputs":{"default":[],"items":{"type":"string"},"title":"Mismatched Inputs","type":"array"},"data_origin":{"anyOf":[{"enum":["real","simulado","nao_declarada"],"type":"string"},{"type":"null"}],"default":null,"title":"Data Origin"},"source":{"anyOf":[{"$ref":"#/$defs/Source"},{"type":"null"}],"default":null},"metric":{"$ref":"#/$defs/Metric"},"secondary_metrics":{"default":[],"items":{"$ref":"#/$defs/Metric"},"title":"Secondary Metrics","type":"array"},"counts":{"additionalProperties":{"type":"integer"},"default":{},"title":"Counts","type":"object"},"items":{"default":[],"items":{"$ref":"#/$defs/Item"},"title":"Items","type":"array"},"reasons":{"default":[],"items":{"$ref":"#/$defs/Reason"},"title":"Reasons","type":"array"},"limitations":{"default":[],"items":{"type":"string"},"title":"Limitations","type":"array"},"latest_attempt":{"anyOf":[{"$ref":"#/$defs/LatestAttempt"},{"type":"null"}],"default":null},"critical_history":{"default":[],"items":{"$ref":"#/$defs/CriticalRecord"},"title":"Critical History","type":"array"},"gate":{"anyOf":[{"$ref":"#/$defs/QualityGate"},{"type":"null"}],"default":null,"description":"só no indicador quality_gate"}},"required":["id","label","classification","availability","freshness","required_inputs","metric"],"title":"Indicator","type":"object","allOf":[{"if":{"properties":{"availability":{"enum":["ausente","invalido","nao_aplicavel"]}},"required":["availability"]},"then":{"properties":{"classification":{"type":"null"}}}},{"if":{"properties":{"availability":{"const":"incompleto"}},"required":["availability"]},"then":{"properties":{"classification":{"not":{"const":"adequado"}}}}},{"if":{"properties":{"availability":{"const":"ausente"}},"required":["availability"]},"then":{"properties":{"freshness":{"type":"null"}}}}]},"Indicators":{"additionalProperties":false,"properties":{"specification_quality":{"$ref":"#/$defs/Indicator"},"requirement_coverage":{"$ref":"#/$defs/Indicator"},"specification_compliance":{"$ref":"#/$defs/Indicator"},"test_pass_rate":{"$ref":"#/$defs/Indicator"},"code_mutation_score":{"$ref":"#/$defs/Indicator"},"specification_mutation_score":{"$ref":"#/$defs/Indicator"},"quality_gate":{"$ref":"#/$defs/Indicator"}},"required":["specification_quality","requirement_coverage","specification_compliance","test_pass_rate","code_mutation_score","specification_mutation_score","quality_gate"],"title":"Indicators","type":"object"},"Item":{"additionalProperties":false,"properties":{"id":{"title":"Id","type":"string"},"kind":{"enum":["criterio","requisito","teste","mutante","alerta"],"title":"Kind","type":"string"},"state":{"title":"State","type":"string"},"origin":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Origin"},"evidence_level":{"anyOf":[{"enum":["experimental","revisada"],"type":"string"},{"type":"null"}],"default":null,"title":"Evidence Level"},"probable_origin":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Probable Origin"},"confirmed_origin":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Confirmed Origin"},"inferred_fields":{"default":[],"items":{"type":"string"},"title":"Inferred Fields","type":"array"},"equivalence_claim_pending":{"anyOf":[{"type":"boolean"},{"type":"null"}],"default":null,"title":"Equivalence Claim Pending"},"reasons":{"default":[],"items":{"type":"string"},"title":"Reasons","type":"array"},"limitations":{"default":[],"items":{"type":"string"},"title":"Limitations","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["id","kind","state"],"title":"Item","type":"object"},"LatestAttempt":{"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"finished_at":{"anyOf":[{"type":"string"},{"type":"null"}],"title":"Finished At"},"run_status":{"enum":["completa","incompleta"],"title":"Run Status","type":"string"},"artifact_availability":{"enum":["disponivel","ausente","incompleto","invalido"],"title":"Artifact Availability","type":"string"},"mismatched_inputs":{"default":[],"items":{"type":"string"},"title":"Mismatched Inputs","type":"array"}},"required":["run_id","finished_at","run_status","artifact_availability"],"title":"LatestAttempt","type":"object"},"Metric":{"additionalProperties":false,"properties":{"name":{"title":"Name","type":"string"},"label":{"title":"Label","type":"string"},"value":{"anyOf":[{"type":"number"},{"type":"null"}],"title":"Value"},"numerator":{"anyOf":[{"type":"integer"},{"type":"null"}],"title":"Numerator"},"denominator":{"anyOf":[{"type":"integer"},{"type":"null"}],"title":"Denominator"},"unit":{"const":"percent","default":"percent","title":"Unit","type":"string"},"display":{"title":"Display","type":"string"},"inferred":{"default":false,"title":"Inferred","type":"boolean"},"bounds":{"anyOf":[{"$ref":"#/$defs/Bounds"},{"type":"null"}],"default":null},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["name","label","value","numerator","denominator","display"],"title":"Metric","type":"object","allOf":[{"if":{"properties":{"value":{"type":"number"}},"required":["value"]},"then":{"properties":{"evidence":{"minItems":1}},"required":["evidence"]}}]},"ProjectInfo":{"additionalProperties":false,"properties":{"data_origin":{"enum":["real","simulado","nao_declarada"],"title":"Data Origin","type":"string"}},"required":["data_origin"],"title":"ProjectInfo","type":"object"},"QualityGate":{"additionalProperties":false,"description":"Gate calculado pelo núcleo, pela mesma função que define o código de saída (N-01).\n\n``aprovado`` é aprovação integral. ``aprovado_com_excecoes`` (código 0, só no perfil padrão)\né aprovação com exceções humanas autorizadas: nunca equivale a ``aprovado`` (D-HO-07).","properties":{"code":{"enum":[0,1,2],"title":"Code","type":"integer"},"status":{"enum":["aprovado","aprovado_com_excecoes","reprovado","incompleto"],"title":"Status","type":"string"},"profile":{"enum":["padrao","oficial"],"title":"Profile","type":"string"},"reasons":{"items":{"$ref":"#/$defs/GateReason"},"title":"Reasons","type":"array"}},"required":["code","status","profile","reasons"],"title":"QualityGate","type":"object"},"QualitySummary":{"additionalProperties":false,"properties":{"counts":{"additionalProperties":{"type":"integer"},"title":"Counts","type":"object"},"unresolved_critical":{"items":{"$ref":"#/$defs/UnresolvedCritical"},"title":"Unresolved Critical","type":"array"}},"required":["counts","unresolved_critical"],"title":"QualitySummary","type":"object"},"Reason":{"additionalProperties":false,"properties":{"code":{"title":"Code","type":"string"},"message":{"title":"Message","type":"string"},"items":{"default":[],"items":{"type":"string"},"title":"Items","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["code","message"],"title":"Reason","type":"object"},"Reference":{"additionalProperties":false,"properties":{"source":{"enum":["projeto","execucao_base"],"title":"Source","type":"string"},"run_id":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Run Id"},"inputs":{"additionalProperties":{"anyOf":[{"type":"string"},{"type":"null"}]},"title":"Inputs","type":"object"}},"required":["source","inputs"],"title":"Reference","type":"object"},"Resolution":{"additionalProperties":false,"properties":{"kind":{"enum":["revalidado","especificacao_alterada","misto"],"title":"Kind","type":"string"},"run_id":{"title":"Run Id","type":"string"},"items":{"items":{"type":"string"},"title":"Items","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["kind","run_id","items"],"title":"Resolution","type":"object"},"RunRef":{"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"command":{"title":"Command","type":"string"},"finished_at":{"anyOf":[{"type":"string"},{"type":"null"}],"title":"Finished At"},"status":{"enum":["completa","incompleta"],"title":"Status","type":"string"},"format":{"description":"sdqe_version do manifest: define o formato dos artefatos","title":"Format","type":"string"},"data_origin":{"enum":["real","simulado","nao_declarada"],"title":"Data Origin","type":"string"},"inputs":{"additionalProperties":{"anyOf":[{"type":"string"},{"type":"null"}]},"title":"Inputs","type":"object"}},"required":["run_id","command","finished_at","status","format","data_origin","inputs"],"title":"RunRef","type":"object"},"Snapshot":{"additionalProperties":false,"properties":{"temporal":{"$ref":"#/$defs/Temporal"},"completeness":{"$ref":"#/$defs/Completeness"},"quality":{"$ref":"#/$defs/QualitySummary"},"newer_failed_attempts":{"items":{"$ref":"#/$defs/Attempt"},"title":"Newer Failed Attempts","type":"array"}},"required":["temporal","completeness","quality","newer_failed_attempts"],"title":"Snapshot","type":"object"},"Source":{"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"command":{"title":"Command","type":"string"},"artifacts":{"items":{"type":"string"},"title":"Artifacts","type":"array"},"complementary":{"default":[],"items":{"$ref":"#/$defs/Complementary"},"title":"Complementary","type":"array"}},"required":["run_id","command","artifacts"],"title":"Source","type":"object"},"Temporal":{"additionalProperties":false,"properties":{"consistent":{"title":"Consistent","type":"boolean"},"stale":{"items":{"type":"string"},"title":"Stale","type":"array"}},"required":["consistent","stale"],"title":"Temporal","type":"object"},"UnresolvedCritical":{"additionalProperties":false,"properties":{"indicator":{"title":"Indicator","type":"string"},"run_id":{"title":"Run Id","type":"string"},"items":{"items":{"type":"string"},"title":"Items","type":"array"}},"required":["indicator","run_id","items"],"title":"UnresolvedCritical","type":"object"}},"additionalProperties":false,"properties":{"schema_version":{"const":"1.0","default":"1.0","title":"Schema Version","type":"string"},"kind":{"const":"indicators","default":"indicators","title":"Kind","type":"string"},"indicators_version":{"const":"indicators.v1","default":"indicators.v1","title":"Indicators Version","type":"string"},"generator":{"$ref":"#/$defs/Generator"},"project":{"$ref":"#/$defs/ProjectInfo"},"as_of":{"anyOf":[{"type":"string"},{"type":"null"}],"description":"maior finished_at das execuções usadas","title":"As Of"},"reference":{"$ref":"#/$defs/Reference"},"runs":{"items":{"$ref":"#/$defs/RunRef"},"title":"Runs","type":"array"},"artifacts":{"items":{"$ref":"#/$defs/ArtifactRef"},"title":"Artifacts","type":"array"},"evidence":{"items":{"$ref":"#/$defs/Evidence"},"title":"Evidence","type":"array"},"indicators":{"$ref":"#/$defs/Indicators"},"snapshot":{"$ref":"#/$defs/Snapshot"}},"required":["generator","project","as_of","reference","runs","artifacts","evidence","indicators","snapshot"],"title":"IndicatorsDocument","type":"object","$id":"sdqe/indicators/1.0"};
const schema32 = {"additionalProperties":false,"properties":{"name":{"const":"sdqe","default":"sdqe","title":"Name","type":"string"},"version":{"title":"Version","type":"string"}},"required":["version"],"title":"Generator","type":"object"};
const schema33 = {"additionalProperties":false,"properties":{"data_origin":{"enum":["real","simulado","nao_declarada"],"title":"Data Origin","type":"string"}},"required":["data_origin"],"title":"ProjectInfo","type":"object"};
const schema34 = {"additionalProperties":false,"properties":{"source":{"enum":["projeto","execucao_base"],"title":"Source","type":"string"},"run_id":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Run Id"},"inputs":{"additionalProperties":{"anyOf":[{"type":"string"},{"type":"null"}]},"title":"Inputs","type":"object"}},"required":["source","inputs"],"title":"Reference","type":"object"};
const schema35 = {"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"command":{"title":"Command","type":"string"},"finished_at":{"anyOf":[{"type":"string"},{"type":"null"}],"title":"Finished At"},"status":{"enum":["completa","incompleta"],"title":"Status","type":"string"},"format":{"description":"sdqe_version do manifest: define o formato dos artefatos","title":"Format","type":"string"},"data_origin":{"enum":["real","simulado","nao_declarada"],"title":"Data Origin","type":"string"},"inputs":{"additionalProperties":{"anyOf":[{"type":"string"},{"type":"null"}]},"title":"Inputs","type":"object"}},"required":["run_id","command","finished_at","status","format","data_origin","inputs"],"title":"RunRef","type":"object"};
const schema36 = {"additionalProperties":false,"properties":{"id":{"description":"<run_id>/<kind>","title":"Id","type":"string"},"run_id":{"title":"Run Id","type":"string"},"kind":{"title":"Kind","type":"string"},"path":{"title":"Path","type":"string"},"sha256":{"title":"Sha256","type":"string"}},"required":["id","run_id","kind","path","sha256"],"title":"ArtifactRef","type":"object"};
const schema37 = {"additionalProperties":false,"properties":{"id":{"title":"Id","type":"string"},"artifact":{"title":"Artifact","type":"string"},"pointer":{"title":"Pointer","type":"string"},"line":{"anyOf":[{"type":"integer"},{"type":"null"}],"default":null,"title":"Line"},"excerpt":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Excerpt"}},"required":["id","artifact","pointer"],"title":"Evidence","type":"object"};
const func1 = Object.prototype.hasOwnProperty;
const schema38 = {"additionalProperties":false,"properties":{"specification_quality":{"$ref":"#/$defs/Indicator"},"requirement_coverage":{"$ref":"#/$defs/Indicator"},"specification_compliance":{"$ref":"#/$defs/Indicator"},"test_pass_rate":{"$ref":"#/$defs/Indicator"},"code_mutation_score":{"$ref":"#/$defs/Indicator"},"specification_mutation_score":{"$ref":"#/$defs/Indicator"},"quality_gate":{"$ref":"#/$defs/Indicator"}},"required":["specification_quality","requirement_coverage","specification_compliance","test_pass_rate","code_mutation_score","specification_mutation_score","quality_gate"],"title":"Indicators","type":"object"};
const schema39 = {"additionalProperties":false,"properties":{"id":{"title":"Id","type":"string"},"label":{"title":"Label","type":"string"},"classification":{"anyOf":[{"enum":["adequado","atencao","critico"],"type":"string"},{"type":"null"}],"title":"Classification"},"availability":{"enum":["disponivel","ausente","incompleto","invalido","nao_aplicavel"],"title":"Availability","type":"string"},"availability_reason":{"anyOf":[{"$ref":"#/$defs/Reason"},{"type":"null"}],"default":null},"freshness":{"anyOf":[{"enum":["atual","desatualizado"],"type":"string"},{"type":"null"}],"title":"Freshness"},"required_inputs":{"items":{"type":"string"},"title":"Required Inputs","type":"array"},"mismatched_inputs":{"default":[],"items":{"type":"string"},"title":"Mismatched Inputs","type":"array"},"data_origin":{"anyOf":[{"enum":["real","simulado","nao_declarada"],"type":"string"},{"type":"null"}],"default":null,"title":"Data Origin"},"source":{"anyOf":[{"$ref":"#/$defs/Source"},{"type":"null"}],"default":null},"metric":{"$ref":"#/$defs/Metric"},"secondary_metrics":{"default":[],"items":{"$ref":"#/$defs/Metric"},"title":"Secondary Metrics","type":"array"},"counts":{"additionalProperties":{"type":"integer"},"default":{},"title":"Counts","type":"object"},"items":{"default":[],"items":{"$ref":"#/$defs/Item"},"title":"Items","type":"array"},"reasons":{"default":[],"items":{"$ref":"#/$defs/Reason"},"title":"Reasons","type":"array"},"limitations":{"default":[],"items":{"type":"string"},"title":"Limitations","type":"array"},"latest_attempt":{"anyOf":[{"$ref":"#/$defs/LatestAttempt"},{"type":"null"}],"default":null},"critical_history":{"default":[],"items":{"$ref":"#/$defs/CriticalRecord"},"title":"Critical History","type":"array"},"gate":{"anyOf":[{"$ref":"#/$defs/QualityGate"},{"type":"null"}],"default":null,"description":"só no indicador quality_gate"}},"required":["id","label","classification","availability","freshness","required_inputs","metric"],"title":"Indicator","type":"object","allOf":[{"if":{"properties":{"availability":{"enum":["ausente","invalido","nao_aplicavel"]}},"required":["availability"]},"then":{"properties":{"classification":{"type":"null"}}}},{"if":{"properties":{"availability":{"const":"incompleto"}},"required":["availability"]},"then":{"properties":{"classification":{"not":{"const":"adequado"}}}}},{"if":{"properties":{"availability":{"const":"ausente"}},"required":["availability"]},"then":{"properties":{"freshness":{"type":"null"}}}}]};
const schema40 = {"additionalProperties":false,"properties":{"code":{"title":"Code","type":"string"},"message":{"title":"Message","type":"string"},"items":{"default":[],"items":{"type":"string"},"title":"Items","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["code","message"],"title":"Reason","type":"object"};
const schema45 = {"additionalProperties":false,"properties":{"id":{"title":"Id","type":"string"},"kind":{"enum":["criterio","requisito","teste","mutante","alerta"],"title":"Kind","type":"string"},"state":{"title":"State","type":"string"},"origin":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Origin"},"evidence_level":{"anyOf":[{"enum":["experimental","revisada"],"type":"string"},{"type":"null"}],"default":null,"title":"Evidence Level"},"probable_origin":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Probable Origin"},"confirmed_origin":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Confirmed Origin"},"inferred_fields":{"default":[],"items":{"type":"string"},"title":"Inferred Fields","type":"array"},"equivalence_claim_pending":{"anyOf":[{"type":"boolean"},{"type":"null"}],"default":null,"title":"Equivalence Claim Pending"},"reasons":{"default":[],"items":{"type":"string"},"title":"Reasons","type":"array"},"limitations":{"default":[],"items":{"type":"string"},"title":"Limitations","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["id","kind","state"],"title":"Item","type":"object"};
const schema47 = {"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"finished_at":{"anyOf":[{"type":"string"},{"type":"null"}],"title":"Finished At"},"run_status":{"enum":["completa","incompleta"],"title":"Run Status","type":"string"},"artifact_availability":{"enum":["disponivel","ausente","incompleto","invalido"],"title":"Artifact Availability","type":"string"},"mismatched_inputs":{"default":[],"items":{"type":"string"},"title":"Mismatched Inputs","type":"array"}},"required":["run_id","finished_at","run_status","artifact_availability"],"title":"LatestAttempt","type":"object"};
const schema41 = {"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"command":{"title":"Command","type":"string"},"artifacts":{"items":{"type":"string"},"title":"Artifacts","type":"array"},"complementary":{"default":[],"items":{"$ref":"#/$defs/Complementary"},"title":"Complementary","type":"array"}},"required":["run_id","command","artifacts"],"title":"Source","type":"object"};
const schema42 = {"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"artifact":{"title":"Artifact","type":"string"},"purpose":{"title":"Purpose","type":"string"},"hashes_checked":{"items":{"type":"string"},"title":"Hashes Checked","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["run_id","artifact","purpose","hashes_checked"],"title":"Complementary","type":"object"};

function validate23(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate23.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.run_id === undefined){
const err0 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
if(data.command === undefined){
const err1 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "command"},message:"must have required property '"+"command"+"'"};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
if(data.artifacts === undefined){
const err2 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "artifacts"},message:"must have required property '"+"artifacts"+"'"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
for(const key0 in data){
if(!((((key0 === "run_id") || (key0 === "command")) || (key0 === "artifacts")) || (key0 === "complementary"))){
const err3 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
}
if(data.run_id !== undefined){
if(typeof data.run_id !== "string"){
const err4 = {instancePath:instancePath+"/run_id",schemaPath:"#/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
}
if(data.command !== undefined){
if(typeof data.command !== "string"){
const err5 = {instancePath:instancePath+"/command",schemaPath:"#/properties/command/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
}
if(data.artifacts !== undefined){
let data2 = data.artifacts;
if(Array.isArray(data2)){
const len0 = data2.length;
for(let i0=0; i0<len0; i0++){
if(typeof data2[i0] !== "string"){
const err6 = {instancePath:instancePath+"/artifacts/" + i0,schemaPath:"#/properties/artifacts/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
}
}
else {
const err7 = {instancePath:instancePath+"/artifacts",schemaPath:"#/properties/artifacts/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
}
if(data.complementary !== undefined){
let data4 = data.complementary;
if(Array.isArray(data4)){
const len1 = data4.length;
for(let i1=0; i1<len1; i1++){
let data5 = data4[i1];
if(data5 && typeof data5 == "object" && !Array.isArray(data5)){
if(data5.run_id === undefined){
const err8 = {instancePath:instancePath+"/complementary/" + i1,schemaPath:"#/$defs/Complementary/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
if(data5.artifact === undefined){
const err9 = {instancePath:instancePath+"/complementary/" + i1,schemaPath:"#/$defs/Complementary/required",keyword:"required",params:{missingProperty: "artifact"},message:"must have required property '"+"artifact"+"'"};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
if(data5.purpose === undefined){
const err10 = {instancePath:instancePath+"/complementary/" + i1,schemaPath:"#/$defs/Complementary/required",keyword:"required",params:{missingProperty: "purpose"},message:"must have required property '"+"purpose"+"'"};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
if(data5.hashes_checked === undefined){
const err11 = {instancePath:instancePath+"/complementary/" + i1,schemaPath:"#/$defs/Complementary/required",keyword:"required",params:{missingProperty: "hashes_checked"},message:"must have required property '"+"hashes_checked"+"'"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
for(const key1 in data5){
if(!(((((key1 === "run_id") || (key1 === "artifact")) || (key1 === "purpose")) || (key1 === "hashes_checked")) || (key1 === "evidence"))){
const err12 = {instancePath:instancePath+"/complementary/" + i1,schemaPath:"#/$defs/Complementary/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key1},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
}
if(data5.run_id !== undefined){
if(typeof data5.run_id !== "string"){
const err13 = {instancePath:instancePath+"/complementary/" + i1+"/run_id",schemaPath:"#/$defs/Complementary/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
}
if(data5.artifact !== undefined){
if(typeof data5.artifact !== "string"){
const err14 = {instancePath:instancePath+"/complementary/" + i1+"/artifact",schemaPath:"#/$defs/Complementary/properties/artifact/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
}
if(data5.purpose !== undefined){
if(typeof data5.purpose !== "string"){
const err15 = {instancePath:instancePath+"/complementary/" + i1+"/purpose",schemaPath:"#/$defs/Complementary/properties/purpose/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
}
if(data5.hashes_checked !== undefined){
let data9 = data5.hashes_checked;
if(Array.isArray(data9)){
const len2 = data9.length;
for(let i2=0; i2<len2; i2++){
if(typeof data9[i2] !== "string"){
const err16 = {instancePath:instancePath+"/complementary/" + i1+"/hashes_checked/" + i2,schemaPath:"#/$defs/Complementary/properties/hashes_checked/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err16];
}
else {
vErrors.push(err16);
}
errors++;
}
}
}
else {
const err17 = {instancePath:instancePath+"/complementary/" + i1+"/hashes_checked",schemaPath:"#/$defs/Complementary/properties/hashes_checked/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err17];
}
else {
vErrors.push(err17);
}
errors++;
}
}
if(data5.evidence !== undefined){
let data11 = data5.evidence;
if(Array.isArray(data11)){
const len3 = data11.length;
for(let i3=0; i3<len3; i3++){
if(typeof data11[i3] !== "string"){
const err18 = {instancePath:instancePath+"/complementary/" + i1+"/evidence/" + i3,schemaPath:"#/$defs/Complementary/properties/evidence/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err18];
}
else {
vErrors.push(err18);
}
errors++;
}
}
}
else {
const err19 = {instancePath:instancePath+"/complementary/" + i1+"/evidence",schemaPath:"#/$defs/Complementary/properties/evidence/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err19];
}
else {
vErrors.push(err19);
}
errors++;
}
}
}
else {
const err20 = {instancePath:instancePath+"/complementary/" + i1,schemaPath:"#/$defs/Complementary/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err20];
}
else {
vErrors.push(err20);
}
errors++;
}
}
}
else {
const err21 = {instancePath:instancePath+"/complementary",schemaPath:"#/properties/complementary/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err21];
}
else {
vErrors.push(err21);
}
errors++;
}
}
}
else {
const err22 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err22];
}
else {
vErrors.push(err22);
}
errors++;
}
validate23.errors = vErrors;
return errors === 0;
}
validate23.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};

const schema43 = {"additionalProperties":false,"properties":{"name":{"title":"Name","type":"string"},"label":{"title":"Label","type":"string"},"value":{"anyOf":[{"type":"number"},{"type":"null"}],"title":"Value"},"numerator":{"anyOf":[{"type":"integer"},{"type":"null"}],"title":"Numerator"},"denominator":{"anyOf":[{"type":"integer"},{"type":"null"}],"title":"Denominator"},"unit":{"const":"percent","default":"percent","title":"Unit","type":"string"},"display":{"title":"Display","type":"string"},"inferred":{"default":false,"title":"Inferred","type":"boolean"},"bounds":{"anyOf":[{"$ref":"#/$defs/Bounds"},{"type":"null"}],"default":null},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["name","label","value","numerator","denominator","display"],"title":"Metric","type":"object","allOf":[{"if":{"properties":{"value":{"type":"number"}},"required":["value"]},"then":{"properties":{"evidence":{"minItems":1}},"required":["evidence"]}}]};
const schema44 = {"additionalProperties":false,"properties":{"low":{"title":"Low","type":"number"},"high":{"title":"High","type":"number"}},"required":["low","high"],"title":"Bounds","type":"object"};

function validate25(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate25.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
const _errs2 = errors;
let valid1 = true;
const _errs3 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
let missing0;
if((data.value === undefined) && (missing0 = "value")){
const err0 = {};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
else {
if(data.value !== undefined){
if(!(typeof data.value == "number")){
const err1 = {};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
}
}
}
var _valid0 = _errs3 === errors;
errors = _errs2;
if(vErrors !== null){
if(_errs2){
vErrors.length = _errs2;
}
else {
vErrors = null;
}
}
if(_valid0){
const _errs6 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.evidence === undefined){
const err2 = {instancePath,schemaPath:"#/allOf/0/then/required",keyword:"required",params:{missingProperty: "evidence"},message:"must have required property '"+"evidence"+"'"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
if(data.evidence !== undefined){
let data1 = data.evidence;
if(Array.isArray(data1)){
if(data1.length < 1){
const err3 = {instancePath:instancePath+"/evidence",schemaPath:"#/allOf/0/then/properties/evidence/minItems",keyword:"minItems",params:{limit: 1},message:"must NOT have fewer than 1 items"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
}
}
}
var _valid0 = _errs6 === errors;
valid1 = _valid0;
if(valid1){
var props0 = {};
props0.evidence = true;
props0.value = true;
}
}
if(!valid1){
const err4 = {instancePath,schemaPath:"#/allOf/0/if",keyword:"if",params:{failingKeyword: "then"},message:"must match \"then\" schema"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.name === undefined){
const err5 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "name"},message:"must have required property '"+"name"+"'"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
if(data.label === undefined){
const err6 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "label"},message:"must have required property '"+"label"+"'"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
if(data.value === undefined){
const err7 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "value"},message:"must have required property '"+"value"+"'"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
if(data.numerator === undefined){
const err8 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "numerator"},message:"must have required property '"+"numerator"+"'"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
if(data.denominator === undefined){
const err9 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "denominator"},message:"must have required property '"+"denominator"+"'"};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
if(data.display === undefined){
const err10 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "display"},message:"must have required property '"+"display"+"'"};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
for(const key0 in data){
if(!(func1.call(schema43.properties, key0))){
const err11 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
}
if(data.name !== undefined){
if(typeof data.name !== "string"){
const err12 = {instancePath:instancePath+"/name",schemaPath:"#/properties/name/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
}
if(data.label !== undefined){
if(typeof data.label !== "string"){
const err13 = {instancePath:instancePath+"/label",schemaPath:"#/properties/label/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
}
if(data.value !== undefined){
let data4 = data.value;
const _errs14 = errors;
let valid5 = false;
const _errs15 = errors;
if(!(typeof data4 == "number")){
const err14 = {instancePath:instancePath+"/value",schemaPath:"#/properties/value/anyOf/0/type",keyword:"type",params:{type: "number"},message:"must be number"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
var _valid1 = _errs15 === errors;
valid5 = valid5 || _valid1;
const _errs17 = errors;
if(data4 !== null){
const err15 = {instancePath:instancePath+"/value",schemaPath:"#/properties/value/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
var _valid1 = _errs17 === errors;
valid5 = valid5 || _valid1;
if(!valid5){
const err16 = {instancePath:instancePath+"/value",schemaPath:"#/properties/value/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err16];
}
else {
vErrors.push(err16);
}
errors++;
}
else {
errors = _errs14;
if(vErrors !== null){
if(_errs14){
vErrors.length = _errs14;
}
else {
vErrors = null;
}
}
}
}
if(data.numerator !== undefined){
let data5 = data.numerator;
const _errs20 = errors;
let valid6 = false;
const _errs21 = errors;
if(!((typeof data5 == "number") && (!(data5 % 1) && !isNaN(data5)))){
const err17 = {instancePath:instancePath+"/numerator",schemaPath:"#/properties/numerator/anyOf/0/type",keyword:"type",params:{type: "integer"},message:"must be integer"};
if(vErrors === null){
vErrors = [err17];
}
else {
vErrors.push(err17);
}
errors++;
}
var _valid2 = _errs21 === errors;
valid6 = valid6 || _valid2;
const _errs23 = errors;
if(data5 !== null){
const err18 = {instancePath:instancePath+"/numerator",schemaPath:"#/properties/numerator/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err18];
}
else {
vErrors.push(err18);
}
errors++;
}
var _valid2 = _errs23 === errors;
valid6 = valid6 || _valid2;
if(!valid6){
const err19 = {instancePath:instancePath+"/numerator",schemaPath:"#/properties/numerator/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err19];
}
else {
vErrors.push(err19);
}
errors++;
}
else {
errors = _errs20;
if(vErrors !== null){
if(_errs20){
vErrors.length = _errs20;
}
else {
vErrors = null;
}
}
}
}
if(data.denominator !== undefined){
let data6 = data.denominator;
const _errs26 = errors;
let valid7 = false;
const _errs27 = errors;
if(!((typeof data6 == "number") && (!(data6 % 1) && !isNaN(data6)))){
const err20 = {instancePath:instancePath+"/denominator",schemaPath:"#/properties/denominator/anyOf/0/type",keyword:"type",params:{type: "integer"},message:"must be integer"};
if(vErrors === null){
vErrors = [err20];
}
else {
vErrors.push(err20);
}
errors++;
}
var _valid3 = _errs27 === errors;
valid7 = valid7 || _valid3;
const _errs29 = errors;
if(data6 !== null){
const err21 = {instancePath:instancePath+"/denominator",schemaPath:"#/properties/denominator/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err21];
}
else {
vErrors.push(err21);
}
errors++;
}
var _valid3 = _errs29 === errors;
valid7 = valid7 || _valid3;
if(!valid7){
const err22 = {instancePath:instancePath+"/denominator",schemaPath:"#/properties/denominator/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err22];
}
else {
vErrors.push(err22);
}
errors++;
}
else {
errors = _errs26;
if(vErrors !== null){
if(_errs26){
vErrors.length = _errs26;
}
else {
vErrors = null;
}
}
}
}
if(data.unit !== undefined){
let data7 = data.unit;
if(typeof data7 !== "string"){
const err23 = {instancePath:instancePath+"/unit",schemaPath:"#/properties/unit/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err23];
}
else {
vErrors.push(err23);
}
errors++;
}
if("percent" !== data7){
const err24 = {instancePath:instancePath+"/unit",schemaPath:"#/properties/unit/const",keyword:"const",params:{allowedValue: "percent"},message:"must be equal to constant"};
if(vErrors === null){
vErrors = [err24];
}
else {
vErrors.push(err24);
}
errors++;
}
}
if(data.display !== undefined){
if(typeof data.display !== "string"){
const err25 = {instancePath:instancePath+"/display",schemaPath:"#/properties/display/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err25];
}
else {
vErrors.push(err25);
}
errors++;
}
}
if(data.inferred !== undefined){
if(typeof data.inferred !== "boolean"){
const err26 = {instancePath:instancePath+"/inferred",schemaPath:"#/properties/inferred/type",keyword:"type",params:{type: "boolean"},message:"must be boolean"};
if(vErrors === null){
vErrors = [err26];
}
else {
vErrors.push(err26);
}
errors++;
}
}
if(data.bounds !== undefined){
let data10 = data.bounds;
const _errs38 = errors;
let valid8 = false;
const _errs39 = errors;
if(data10 && typeof data10 == "object" && !Array.isArray(data10)){
if(data10.low === undefined){
const err27 = {instancePath:instancePath+"/bounds",schemaPath:"#/$defs/Bounds/required",keyword:"required",params:{missingProperty: "low"},message:"must have required property '"+"low"+"'"};
if(vErrors === null){
vErrors = [err27];
}
else {
vErrors.push(err27);
}
errors++;
}
if(data10.high === undefined){
const err28 = {instancePath:instancePath+"/bounds",schemaPath:"#/$defs/Bounds/required",keyword:"required",params:{missingProperty: "high"},message:"must have required property '"+"high"+"'"};
if(vErrors === null){
vErrors = [err28];
}
else {
vErrors.push(err28);
}
errors++;
}
for(const key1 in data10){
if(!((key1 === "low") || (key1 === "high"))){
const err29 = {instancePath:instancePath+"/bounds",schemaPath:"#/$defs/Bounds/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key1},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err29];
}
else {
vErrors.push(err29);
}
errors++;
}
}
if(data10.low !== undefined){
if(!(typeof data10.low == "number")){
const err30 = {instancePath:instancePath+"/bounds/low",schemaPath:"#/$defs/Bounds/properties/low/type",keyword:"type",params:{type: "number"},message:"must be number"};
if(vErrors === null){
vErrors = [err30];
}
else {
vErrors.push(err30);
}
errors++;
}
}
if(data10.high !== undefined){
if(!(typeof data10.high == "number")){
const err31 = {instancePath:instancePath+"/bounds/high",schemaPath:"#/$defs/Bounds/properties/high/type",keyword:"type",params:{type: "number"},message:"must be number"};
if(vErrors === null){
vErrors = [err31];
}
else {
vErrors.push(err31);
}
errors++;
}
}
}
else {
const err32 = {instancePath:instancePath+"/bounds",schemaPath:"#/$defs/Bounds/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err32];
}
else {
vErrors.push(err32);
}
errors++;
}
var _valid4 = _errs39 === errors;
valid8 = valid8 || _valid4;
const _errs47 = errors;
if(data10 !== null){
const err33 = {instancePath:instancePath+"/bounds",schemaPath:"#/properties/bounds/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err33];
}
else {
vErrors.push(err33);
}
errors++;
}
var _valid4 = _errs47 === errors;
valid8 = valid8 || _valid4;
if(!valid8){
const err34 = {instancePath:instancePath+"/bounds",schemaPath:"#/properties/bounds/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err34];
}
else {
vErrors.push(err34);
}
errors++;
}
else {
errors = _errs38;
if(vErrors !== null){
if(_errs38){
vErrors.length = _errs38;
}
else {
vErrors = null;
}
}
}
}
if(data.evidence !== undefined){
let data13 = data.evidence;
if(Array.isArray(data13)){
const len0 = data13.length;
for(let i0=0; i0<len0; i0++){
if(typeof data13[i0] !== "string"){
const err35 = {instancePath:instancePath+"/evidence/" + i0,schemaPath:"#/properties/evidence/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err35];
}
else {
vErrors.push(err35);
}
errors++;
}
}
}
else {
const err36 = {instancePath:instancePath+"/evidence",schemaPath:"#/properties/evidence/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err36];
}
else {
vErrors.push(err36);
}
errors++;
}
}
}
else {
const err37 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err37];
}
else {
vErrors.push(err37);
}
errors++;
}
validate25.errors = vErrors;
return errors === 0;
}
validate25.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};

const schema48 = {"additionalProperties":false,"properties":{"run_id":{"title":"Run Id","type":"string"},"finished_at":{"anyOf":[{"type":"string"},{"type":"null"}],"title":"Finished At"},"items":{"items":{"type":"string"},"title":"Items","type":"array"},"resolved":{"title":"Resolved","type":"boolean"},"resolution":{"anyOf":[{"$ref":"#/$defs/Resolution"},{"type":"null"}],"default":null}},"required":["run_id","finished_at","items","resolved"],"title":"CriticalRecord","type":"object"};
const schema49 = {"additionalProperties":false,"properties":{"kind":{"enum":["revalidado","especificacao_alterada","misto"],"title":"Kind","type":"string"},"run_id":{"title":"Run Id","type":"string"},"items":{"items":{"type":"string"},"title":"Items","type":"array"},"evidence":{"default":[],"items":{"type":"string"},"title":"Evidence","type":"array"}},"required":["kind","run_id","items"],"title":"Resolution","type":"object"};

function validate28(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate28.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.run_id === undefined){
const err0 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
if(data.finished_at === undefined){
const err1 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "finished_at"},message:"must have required property '"+"finished_at"+"'"};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
if(data.items === undefined){
const err2 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "items"},message:"must have required property '"+"items"+"'"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
if(data.resolved === undefined){
const err3 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "resolved"},message:"must have required property '"+"resolved"+"'"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
for(const key0 in data){
if(!(((((key0 === "run_id") || (key0 === "finished_at")) || (key0 === "items")) || (key0 === "resolved")) || (key0 === "resolution"))){
const err4 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
}
if(data.run_id !== undefined){
if(typeof data.run_id !== "string"){
const err5 = {instancePath:instancePath+"/run_id",schemaPath:"#/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
}
if(data.finished_at !== undefined){
let data1 = data.finished_at;
const _errs5 = errors;
let valid1 = false;
const _errs6 = errors;
if(typeof data1 !== "string"){
const err6 = {instancePath:instancePath+"/finished_at",schemaPath:"#/properties/finished_at/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
var _valid0 = _errs6 === errors;
valid1 = valid1 || _valid0;
const _errs8 = errors;
if(data1 !== null){
const err7 = {instancePath:instancePath+"/finished_at",schemaPath:"#/properties/finished_at/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
var _valid0 = _errs8 === errors;
valid1 = valid1 || _valid0;
if(!valid1){
const err8 = {instancePath:instancePath+"/finished_at",schemaPath:"#/properties/finished_at/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
else {
errors = _errs5;
if(vErrors !== null){
if(_errs5){
vErrors.length = _errs5;
}
else {
vErrors = null;
}
}
}
}
if(data.items !== undefined){
let data2 = data.items;
if(Array.isArray(data2)){
const len0 = data2.length;
for(let i0=0; i0<len0; i0++){
if(typeof data2[i0] !== "string"){
const err9 = {instancePath:instancePath+"/items/" + i0,schemaPath:"#/properties/items/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
}
}
else {
const err10 = {instancePath:instancePath+"/items",schemaPath:"#/properties/items/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
}
if(data.resolved !== undefined){
if(typeof data.resolved !== "boolean"){
const err11 = {instancePath:instancePath+"/resolved",schemaPath:"#/properties/resolved/type",keyword:"type",params:{type: "boolean"},message:"must be boolean"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
}
if(data.resolution !== undefined){
let data5 = data.resolution;
const _errs17 = errors;
let valid4 = false;
const _errs18 = errors;
if(data5 && typeof data5 == "object" && !Array.isArray(data5)){
if(data5.kind === undefined){
const err12 = {instancePath:instancePath+"/resolution",schemaPath:"#/$defs/Resolution/required",keyword:"required",params:{missingProperty: "kind"},message:"must have required property '"+"kind"+"'"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
if(data5.run_id === undefined){
const err13 = {instancePath:instancePath+"/resolution",schemaPath:"#/$defs/Resolution/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
if(data5.items === undefined){
const err14 = {instancePath:instancePath+"/resolution",schemaPath:"#/$defs/Resolution/required",keyword:"required",params:{missingProperty: "items"},message:"must have required property '"+"items"+"'"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
for(const key1 in data5){
if(!((((key1 === "kind") || (key1 === "run_id")) || (key1 === "items")) || (key1 === "evidence"))){
const err15 = {instancePath:instancePath+"/resolution",schemaPath:"#/$defs/Resolution/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key1},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
}
if(data5.kind !== undefined){
let data6 = data5.kind;
if(typeof data6 !== "string"){
const err16 = {instancePath:instancePath+"/resolution/kind",schemaPath:"#/$defs/Resolution/properties/kind/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err16];
}
else {
vErrors.push(err16);
}
errors++;
}
if(!(((data6 === "revalidado") || (data6 === "especificacao_alterada")) || (data6 === "misto"))){
const err17 = {instancePath:instancePath+"/resolution/kind",schemaPath:"#/$defs/Resolution/properties/kind/enum",keyword:"enum",params:{allowedValues: schema49.properties.kind.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err17];
}
else {
vErrors.push(err17);
}
errors++;
}
}
if(data5.run_id !== undefined){
if(typeof data5.run_id !== "string"){
const err18 = {instancePath:instancePath+"/resolution/run_id",schemaPath:"#/$defs/Resolution/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err18];
}
else {
vErrors.push(err18);
}
errors++;
}
}
if(data5.items !== undefined){
let data8 = data5.items;
if(Array.isArray(data8)){
const len1 = data8.length;
for(let i1=0; i1<len1; i1++){
if(typeof data8[i1] !== "string"){
const err19 = {instancePath:instancePath+"/resolution/items/" + i1,schemaPath:"#/$defs/Resolution/properties/items/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err19];
}
else {
vErrors.push(err19);
}
errors++;
}
}
}
else {
const err20 = {instancePath:instancePath+"/resolution/items",schemaPath:"#/$defs/Resolution/properties/items/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err20];
}
else {
vErrors.push(err20);
}
errors++;
}
}
if(data5.evidence !== undefined){
let data10 = data5.evidence;
if(Array.isArray(data10)){
const len2 = data10.length;
for(let i2=0; i2<len2; i2++){
if(typeof data10[i2] !== "string"){
const err21 = {instancePath:instancePath+"/resolution/evidence/" + i2,schemaPath:"#/$defs/Resolution/properties/evidence/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err21];
}
else {
vErrors.push(err21);
}
errors++;
}
}
}
else {
const err22 = {instancePath:instancePath+"/resolution/evidence",schemaPath:"#/$defs/Resolution/properties/evidence/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err22];
}
else {
vErrors.push(err22);
}
errors++;
}
}
}
else {
const err23 = {instancePath:instancePath+"/resolution",schemaPath:"#/$defs/Resolution/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err23];
}
else {
vErrors.push(err23);
}
errors++;
}
var _valid1 = _errs18 === errors;
valid4 = valid4 || _valid1;
const _errs34 = errors;
if(data5 !== null){
const err24 = {instancePath:instancePath+"/resolution",schemaPath:"#/properties/resolution/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err24];
}
else {
vErrors.push(err24);
}
errors++;
}
var _valid1 = _errs34 === errors;
valid4 = valid4 || _valid1;
if(!valid4){
const err25 = {instancePath:instancePath+"/resolution",schemaPath:"#/properties/resolution/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err25];
}
else {
vErrors.push(err25);
}
errors++;
}
else {
errors = _errs17;
if(vErrors !== null){
if(_errs17){
vErrors.length = _errs17;
}
else {
vErrors = null;
}
}
}
}
}
else {
const err26 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err26];
}
else {
vErrors.push(err26);
}
errors++;
}
validate28.errors = vErrors;
return errors === 0;
}
validate28.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};

const schema50 = {"additionalProperties":false,"description":"Gate calculado pelo núcleo, pela mesma função que define o código de saída (N-01).\n\n``aprovado`` é aprovação integral. ``aprovado_com_excecoes`` (código 0, só no perfil padrão)\né aprovação com exceções humanas autorizadas: nunca equivale a ``aprovado`` (D-HO-07).","properties":{"code":{"enum":[0,1,2],"title":"Code","type":"integer"},"status":{"enum":["aprovado","aprovado_com_excecoes","reprovado","incompleto"],"title":"Status","type":"string"},"profile":{"enum":["padrao","oficial"],"title":"Profile","type":"string"},"reasons":{"items":{"$ref":"#/$defs/GateReason"},"title":"Reasons","type":"array"}},"required":["code","status","profile","reasons"],"title":"QualityGate","type":"object"};
const schema51 = {"additionalProperties":false,"description":"Um motivo do Quality Gate: o que fez a execução não ser aprovada.","properties":{"code":{"title":"Code","type":"string"},"artifact":{"anyOf":[{"type":"string"},{"type":"null"}],"description":"artefato da execução de onde vem o motivo","title":"Artifact"},"items":{"description":"critérios, requisitos, regras, testes ou etapas","items":{"type":"string"},"title":"Items","type":"array"}},"required":["code","artifact","items"],"title":"GateReason","type":"object"};

function validate30(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate30.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.code === undefined){
const err0 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "code"},message:"must have required property '"+"code"+"'"};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
if(data.status === undefined){
const err1 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "status"},message:"must have required property '"+"status"+"'"};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
if(data.profile === undefined){
const err2 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "profile"},message:"must have required property '"+"profile"+"'"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
if(data.reasons === undefined){
const err3 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "reasons"},message:"must have required property '"+"reasons"+"'"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
for(const key0 in data){
if(!((((key0 === "code") || (key0 === "status")) || (key0 === "profile")) || (key0 === "reasons"))){
const err4 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
}
if(data.code !== undefined){
let data0 = data.code;
if(!((typeof data0 == "number") && (!(data0 % 1) && !isNaN(data0)))){
const err5 = {instancePath:instancePath+"/code",schemaPath:"#/properties/code/type",keyword:"type",params:{type: "integer"},message:"must be integer"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
if(!(((data0 === 0) || (data0 === 1)) || (data0 === 2))){
const err6 = {instancePath:instancePath+"/code",schemaPath:"#/properties/code/enum",keyword:"enum",params:{allowedValues: schema50.properties.code.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
}
if(data.status !== undefined){
let data1 = data.status;
if(typeof data1 !== "string"){
const err7 = {instancePath:instancePath+"/status",schemaPath:"#/properties/status/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
if(!((((data1 === "aprovado") || (data1 === "aprovado_com_excecoes")) || (data1 === "reprovado")) || (data1 === "incompleto"))){
const err8 = {instancePath:instancePath+"/status",schemaPath:"#/properties/status/enum",keyword:"enum",params:{allowedValues: schema50.properties.status.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
}
if(data.profile !== undefined){
let data2 = data.profile;
if(typeof data2 !== "string"){
const err9 = {instancePath:instancePath+"/profile",schemaPath:"#/properties/profile/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
if(!((data2 === "padrao") || (data2 === "oficial"))){
const err10 = {instancePath:instancePath+"/profile",schemaPath:"#/properties/profile/enum",keyword:"enum",params:{allowedValues: schema50.properties.profile.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
}
if(data.reasons !== undefined){
let data3 = data.reasons;
if(Array.isArray(data3)){
const len0 = data3.length;
for(let i0=0; i0<len0; i0++){
let data4 = data3[i0];
if(data4 && typeof data4 == "object" && !Array.isArray(data4)){
if(data4.code === undefined){
const err11 = {instancePath:instancePath+"/reasons/" + i0,schemaPath:"#/$defs/GateReason/required",keyword:"required",params:{missingProperty: "code"},message:"must have required property '"+"code"+"'"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
if(data4.artifact === undefined){
const err12 = {instancePath:instancePath+"/reasons/" + i0,schemaPath:"#/$defs/GateReason/required",keyword:"required",params:{missingProperty: "artifact"},message:"must have required property '"+"artifact"+"'"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
if(data4.items === undefined){
const err13 = {instancePath:instancePath+"/reasons/" + i0,schemaPath:"#/$defs/GateReason/required",keyword:"required",params:{missingProperty: "items"},message:"must have required property '"+"items"+"'"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
for(const key1 in data4){
if(!(((key1 === "code") || (key1 === "artifact")) || (key1 === "items"))){
const err14 = {instancePath:instancePath+"/reasons/" + i0,schemaPath:"#/$defs/GateReason/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key1},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
}
if(data4.code !== undefined){
if(typeof data4.code !== "string"){
const err15 = {instancePath:instancePath+"/reasons/" + i0+"/code",schemaPath:"#/$defs/GateReason/properties/code/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
}
if(data4.artifact !== undefined){
let data6 = data4.artifact;
const _errs17 = errors;
let valid5 = false;
const _errs18 = errors;
if(typeof data6 !== "string"){
const err16 = {instancePath:instancePath+"/reasons/" + i0+"/artifact",schemaPath:"#/$defs/GateReason/properties/artifact/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err16];
}
else {
vErrors.push(err16);
}
errors++;
}
var _valid0 = _errs18 === errors;
valid5 = valid5 || _valid0;
const _errs20 = errors;
if(data6 !== null){
const err17 = {instancePath:instancePath+"/reasons/" + i0+"/artifact",schemaPath:"#/$defs/GateReason/properties/artifact/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err17];
}
else {
vErrors.push(err17);
}
errors++;
}
var _valid0 = _errs20 === errors;
valid5 = valid5 || _valid0;
if(!valid5){
const err18 = {instancePath:instancePath+"/reasons/" + i0+"/artifact",schemaPath:"#/$defs/GateReason/properties/artifact/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err18];
}
else {
vErrors.push(err18);
}
errors++;
}
else {
errors = _errs17;
if(vErrors !== null){
if(_errs17){
vErrors.length = _errs17;
}
else {
vErrors = null;
}
}
}
}
if(data4.items !== undefined){
let data7 = data4.items;
if(Array.isArray(data7)){
const len1 = data7.length;
for(let i1=0; i1<len1; i1++){
if(typeof data7[i1] !== "string"){
const err19 = {instancePath:instancePath+"/reasons/" + i0+"/items/" + i1,schemaPath:"#/$defs/GateReason/properties/items/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err19];
}
else {
vErrors.push(err19);
}
errors++;
}
}
}
else {
const err20 = {instancePath:instancePath+"/reasons/" + i0+"/items",schemaPath:"#/$defs/GateReason/properties/items/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err20];
}
else {
vErrors.push(err20);
}
errors++;
}
}
}
else {
const err21 = {instancePath:instancePath+"/reasons/" + i0,schemaPath:"#/$defs/GateReason/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err21];
}
else {
vErrors.push(err21);
}
errors++;
}
}
}
else {
const err22 = {instancePath:instancePath+"/reasons",schemaPath:"#/properties/reasons/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err22];
}
else {
vErrors.push(err22);
}
errors++;
}
}
}
else {
const err23 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err23];
}
else {
vErrors.push(err23);
}
errors++;
}
validate30.errors = vErrors;
return errors === 0;
}
validate30.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};


function validate22(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate22.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
const _errs2 = errors;
let valid1 = true;
const _errs3 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
let missing0;
if((data.availability === undefined) && (missing0 = "availability")){
const err0 = {};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
else {
if(data.availability !== undefined){
let data0 = data.availability;
if(!(((data0 === "ausente") || (data0 === "invalido")) || (data0 === "nao_aplicavel"))){
const err1 = {};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
}
}
}
var _valid0 = _errs3 === errors;
errors = _errs2;
if(vErrors !== null){
if(_errs2){
vErrors.length = _errs2;
}
else {
vErrors = null;
}
}
if(_valid0){
const _errs5 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.classification !== undefined){
if(data.classification !== null){
const err2 = {instancePath:instancePath+"/classification",schemaPath:"#/allOf/0/then/properties/classification/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
}
}
var _valid0 = _errs5 === errors;
valid1 = _valid0;
if(valid1){
var props0 = {};
props0.classification = true;
props0.availability = true;
}
}
if(!valid1){
const err3 = {instancePath,schemaPath:"#/allOf/0/if",keyword:"if",params:{failingKeyword: "then"},message:"must match \"then\" schema"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
const _errs9 = errors;
let valid4 = true;
const _errs10 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
let missing1;
if((data.availability === undefined) && (missing1 = "availability")){
const err4 = {};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
else {
if(data.availability !== undefined){
if("incompleto" !== data.availability){
const err5 = {};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
}
}
}
var _valid1 = _errs10 === errors;
errors = _errs9;
if(vErrors !== null){
if(_errs9){
vErrors.length = _errs9;
}
else {
vErrors = null;
}
}
if(_valid1){
const _errs12 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.classification !== undefined){
const _errs14 = errors;
const _errs15 = errors;
if("adequado" !== data.classification){
const err6 = {};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
var valid7 = _errs15 === errors;
if(valid7){
const err7 = {instancePath:instancePath+"/classification",schemaPath:"#/allOf/1/then/properties/classification/not",keyword:"not",params:{},message:"must NOT be valid"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
else {
errors = _errs14;
if(vErrors !== null){
if(_errs14){
vErrors.length = _errs14;
}
else {
vErrors = null;
}
}
}
}
}
var _valid1 = _errs12 === errors;
valid4 = _valid1;
if(valid4){
var props1 = {};
props1.classification = true;
props1.availability = true;
}
}
if(!valid4){
const err8 = {instancePath,schemaPath:"#/allOf/1/if",keyword:"if",params:{failingKeyword: "then"},message:"must match \"then\" schema"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
if(props0 !== true && props1 !== undefined){
if(props1 === true){
props0 = true;
}
else {
props0 = props0 || {};
Object.assign(props0, props1);
}
}
const _errs17 = errors;
let valid8 = true;
const _errs18 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
let missing2;
if((data.availability === undefined) && (missing2 = "availability")){
const err9 = {};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
else {
if(data.availability !== undefined){
if("ausente" !== data.availability){
const err10 = {};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
}
}
}
var _valid2 = _errs18 === errors;
errors = _errs17;
if(vErrors !== null){
if(_errs17){
vErrors.length = _errs17;
}
else {
vErrors = null;
}
}
if(_valid2){
const _errs20 = errors;
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.freshness !== undefined){
if(data.freshness !== null){
const err11 = {instancePath:instancePath+"/freshness",schemaPath:"#/allOf/2/then/properties/freshness/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
}
}
var _valid2 = _errs20 === errors;
valid8 = _valid2;
if(valid8){
var props2 = {};
props2.freshness = true;
props2.availability = true;
}
}
if(!valid8){
const err12 = {instancePath,schemaPath:"#/allOf/2/if",keyword:"if",params:{failingKeyword: "then"},message:"must match \"then\" schema"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
if(props0 !== true && props2 !== undefined){
if(props2 === true){
props0 = true;
}
else {
props0 = props0 || {};
Object.assign(props0, props2);
}
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.id === undefined){
const err13 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "id"},message:"must have required property '"+"id"+"'"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
if(data.label === undefined){
const err14 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "label"},message:"must have required property '"+"label"+"'"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
if(data.classification === undefined){
const err15 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "classification"},message:"must have required property '"+"classification"+"'"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
if(data.availability === undefined){
const err16 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "availability"},message:"must have required property '"+"availability"+"'"};
if(vErrors === null){
vErrors = [err16];
}
else {
vErrors.push(err16);
}
errors++;
}
if(data.freshness === undefined){
const err17 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "freshness"},message:"must have required property '"+"freshness"+"'"};
if(vErrors === null){
vErrors = [err17];
}
else {
vErrors.push(err17);
}
errors++;
}
if(data.required_inputs === undefined){
const err18 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "required_inputs"},message:"must have required property '"+"required_inputs"+"'"};
if(vErrors === null){
vErrors = [err18];
}
else {
vErrors.push(err18);
}
errors++;
}
if(data.metric === undefined){
const err19 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "metric"},message:"must have required property '"+"metric"+"'"};
if(vErrors === null){
vErrors = [err19];
}
else {
vErrors.push(err19);
}
errors++;
}
for(const key0 in data){
if(!(func1.call(schema39.properties, key0))){
const err20 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err20];
}
else {
vErrors.push(err20);
}
errors++;
}
}
if(data.id !== undefined){
if(typeof data.id !== "string"){
const err21 = {instancePath:instancePath+"/id",schemaPath:"#/properties/id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err21];
}
else {
vErrors.push(err21);
}
errors++;
}
}
if(data.label !== undefined){
if(typeof data.label !== "string"){
const err22 = {instancePath:instancePath+"/label",schemaPath:"#/properties/label/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err22];
}
else {
vErrors.push(err22);
}
errors++;
}
}
if(data.classification !== undefined){
let data8 = data.classification;
const _errs29 = errors;
let valid12 = false;
const _errs30 = errors;
if(typeof data8 !== "string"){
const err23 = {instancePath:instancePath+"/classification",schemaPath:"#/properties/classification/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err23];
}
else {
vErrors.push(err23);
}
errors++;
}
if(!(((data8 === "adequado") || (data8 === "atencao")) || (data8 === "critico"))){
const err24 = {instancePath:instancePath+"/classification",schemaPath:"#/properties/classification/anyOf/0/enum",keyword:"enum",params:{allowedValues: schema39.properties.classification.anyOf[0].enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err24];
}
else {
vErrors.push(err24);
}
errors++;
}
var _valid3 = _errs30 === errors;
valid12 = valid12 || _valid3;
const _errs32 = errors;
if(data8 !== null){
const err25 = {instancePath:instancePath+"/classification",schemaPath:"#/properties/classification/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err25];
}
else {
vErrors.push(err25);
}
errors++;
}
var _valid3 = _errs32 === errors;
valid12 = valid12 || _valid3;
if(!valid12){
const err26 = {instancePath:instancePath+"/classification",schemaPath:"#/properties/classification/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err26];
}
else {
vErrors.push(err26);
}
errors++;
}
else {
errors = _errs29;
if(vErrors !== null){
if(_errs29){
vErrors.length = _errs29;
}
else {
vErrors = null;
}
}
}
}
if(data.availability !== undefined){
let data9 = data.availability;
if(typeof data9 !== "string"){
const err27 = {instancePath:instancePath+"/availability",schemaPath:"#/properties/availability/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err27];
}
else {
vErrors.push(err27);
}
errors++;
}
if(!(((((data9 === "disponivel") || (data9 === "ausente")) || (data9 === "incompleto")) || (data9 === "invalido")) || (data9 === "nao_aplicavel"))){
const err28 = {instancePath:instancePath+"/availability",schemaPath:"#/properties/availability/enum",keyword:"enum",params:{allowedValues: schema39.properties.availability.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err28];
}
else {
vErrors.push(err28);
}
errors++;
}
}
if(data.availability_reason !== undefined){
let data10 = data.availability_reason;
const _errs37 = errors;
let valid13 = false;
const _errs38 = errors;
if(data10 && typeof data10 == "object" && !Array.isArray(data10)){
if(data10.code === undefined){
const err29 = {instancePath:instancePath+"/availability_reason",schemaPath:"#/$defs/Reason/required",keyword:"required",params:{missingProperty: "code"},message:"must have required property '"+"code"+"'"};
if(vErrors === null){
vErrors = [err29];
}
else {
vErrors.push(err29);
}
errors++;
}
if(data10.message === undefined){
const err30 = {instancePath:instancePath+"/availability_reason",schemaPath:"#/$defs/Reason/required",keyword:"required",params:{missingProperty: "message"},message:"must have required property '"+"message"+"'"};
if(vErrors === null){
vErrors = [err30];
}
else {
vErrors.push(err30);
}
errors++;
}
for(const key1 in data10){
if(!((((key1 === "code") || (key1 === "message")) || (key1 === "items")) || (key1 === "evidence"))){
const err31 = {instancePath:instancePath+"/availability_reason",schemaPath:"#/$defs/Reason/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key1},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err31];
}
else {
vErrors.push(err31);
}
errors++;
}
}
if(data10.code !== undefined){
if(typeof data10.code !== "string"){
const err32 = {instancePath:instancePath+"/availability_reason/code",schemaPath:"#/$defs/Reason/properties/code/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err32];
}
else {
vErrors.push(err32);
}
errors++;
}
}
if(data10.message !== undefined){
if(typeof data10.message !== "string"){
const err33 = {instancePath:instancePath+"/availability_reason/message",schemaPath:"#/$defs/Reason/properties/message/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err33];
}
else {
vErrors.push(err33);
}
errors++;
}
}
if(data10.items !== undefined){
let data13 = data10.items;
if(Array.isArray(data13)){
const len0 = data13.length;
for(let i0=0; i0<len0; i0++){
if(typeof data13[i0] !== "string"){
const err34 = {instancePath:instancePath+"/availability_reason/items/" + i0,schemaPath:"#/$defs/Reason/properties/items/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err34];
}
else {
vErrors.push(err34);
}
errors++;
}
}
}
else {
const err35 = {instancePath:instancePath+"/availability_reason/items",schemaPath:"#/$defs/Reason/properties/items/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err35];
}
else {
vErrors.push(err35);
}
errors++;
}
}
if(data10.evidence !== undefined){
let data15 = data10.evidence;
if(Array.isArray(data15)){
const len1 = data15.length;
for(let i1=0; i1<len1; i1++){
if(typeof data15[i1] !== "string"){
const err36 = {instancePath:instancePath+"/availability_reason/evidence/" + i1,schemaPath:"#/$defs/Reason/properties/evidence/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err36];
}
else {
vErrors.push(err36);
}
errors++;
}
}
}
else {
const err37 = {instancePath:instancePath+"/availability_reason/evidence",schemaPath:"#/$defs/Reason/properties/evidence/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err37];
}
else {
vErrors.push(err37);
}
errors++;
}
}
}
else {
const err38 = {instancePath:instancePath+"/availability_reason",schemaPath:"#/$defs/Reason/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err38];
}
else {
vErrors.push(err38);
}
errors++;
}
var _valid4 = _errs38 === errors;
valid13 = valid13 || _valid4;
const _errs54 = errors;
if(data10 !== null){
const err39 = {instancePath:instancePath+"/availability_reason",schemaPath:"#/properties/availability_reason/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err39];
}
else {
vErrors.push(err39);
}
errors++;
}
var _valid4 = _errs54 === errors;
valid13 = valid13 || _valid4;
if(!valid13){
const err40 = {instancePath:instancePath+"/availability_reason",schemaPath:"#/properties/availability_reason/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err40];
}
else {
vErrors.push(err40);
}
errors++;
}
else {
errors = _errs37;
if(vErrors !== null){
if(_errs37){
vErrors.length = _errs37;
}
else {
vErrors = null;
}
}
}
}
if(data.freshness !== undefined){
let data17 = data.freshness;
const _errs57 = errors;
let valid20 = false;
const _errs58 = errors;
if(typeof data17 !== "string"){
const err41 = {instancePath:instancePath+"/freshness",schemaPath:"#/properties/freshness/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err41];
}
else {
vErrors.push(err41);
}
errors++;
}
if(!((data17 === "atual") || (data17 === "desatualizado"))){
const err42 = {instancePath:instancePath+"/freshness",schemaPath:"#/properties/freshness/anyOf/0/enum",keyword:"enum",params:{allowedValues: schema39.properties.freshness.anyOf[0].enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err42];
}
else {
vErrors.push(err42);
}
errors++;
}
var _valid5 = _errs58 === errors;
valid20 = valid20 || _valid5;
const _errs60 = errors;
if(data17 !== null){
const err43 = {instancePath:instancePath+"/freshness",schemaPath:"#/properties/freshness/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err43];
}
else {
vErrors.push(err43);
}
errors++;
}
var _valid5 = _errs60 === errors;
valid20 = valid20 || _valid5;
if(!valid20){
const err44 = {instancePath:instancePath+"/freshness",schemaPath:"#/properties/freshness/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err44];
}
else {
vErrors.push(err44);
}
errors++;
}
else {
errors = _errs57;
if(vErrors !== null){
if(_errs57){
vErrors.length = _errs57;
}
else {
vErrors = null;
}
}
}
}
if(data.required_inputs !== undefined){
let data18 = data.required_inputs;
if(Array.isArray(data18)){
const len2 = data18.length;
for(let i2=0; i2<len2; i2++){
if(typeof data18[i2] !== "string"){
const err45 = {instancePath:instancePath+"/required_inputs/" + i2,schemaPath:"#/properties/required_inputs/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err45];
}
else {
vErrors.push(err45);
}
errors++;
}
}
}
else {
const err46 = {instancePath:instancePath+"/required_inputs",schemaPath:"#/properties/required_inputs/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err46];
}
else {
vErrors.push(err46);
}
errors++;
}
}
if(data.mismatched_inputs !== undefined){
let data20 = data.mismatched_inputs;
if(Array.isArray(data20)){
const len3 = data20.length;
for(let i3=0; i3<len3; i3++){
if(typeof data20[i3] !== "string"){
const err47 = {instancePath:instancePath+"/mismatched_inputs/" + i3,schemaPath:"#/properties/mismatched_inputs/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err47];
}
else {
vErrors.push(err47);
}
errors++;
}
}
}
else {
const err48 = {instancePath:instancePath+"/mismatched_inputs",schemaPath:"#/properties/mismatched_inputs/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err48];
}
else {
vErrors.push(err48);
}
errors++;
}
}
if(data.data_origin !== undefined){
let data22 = data.data_origin;
const _errs71 = errors;
let valid25 = false;
const _errs72 = errors;
if(typeof data22 !== "string"){
const err49 = {instancePath:instancePath+"/data_origin",schemaPath:"#/properties/data_origin/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err49];
}
else {
vErrors.push(err49);
}
errors++;
}
if(!(((data22 === "real") || (data22 === "simulado")) || (data22 === "nao_declarada"))){
const err50 = {instancePath:instancePath+"/data_origin",schemaPath:"#/properties/data_origin/anyOf/0/enum",keyword:"enum",params:{allowedValues: schema39.properties.data_origin.anyOf[0].enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err50];
}
else {
vErrors.push(err50);
}
errors++;
}
var _valid6 = _errs72 === errors;
valid25 = valid25 || _valid6;
const _errs74 = errors;
if(data22 !== null){
const err51 = {instancePath:instancePath+"/data_origin",schemaPath:"#/properties/data_origin/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err51];
}
else {
vErrors.push(err51);
}
errors++;
}
var _valid6 = _errs74 === errors;
valid25 = valid25 || _valid6;
if(!valid25){
const err52 = {instancePath:instancePath+"/data_origin",schemaPath:"#/properties/data_origin/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err52];
}
else {
vErrors.push(err52);
}
errors++;
}
else {
errors = _errs71;
if(vErrors !== null){
if(_errs71){
vErrors.length = _errs71;
}
else {
vErrors = null;
}
}
}
}
if(data.source !== undefined){
let data23 = data.source;
const _errs77 = errors;
let valid26 = false;
const _errs78 = errors;
if(!(validate23(data23, {instancePath:instancePath+"/source",parentData:data,parentDataProperty:"source",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate23.errors : vErrors.concat(validate23.errors);
errors = vErrors.length;
}
var _valid7 = _errs78 === errors;
valid26 = valid26 || _valid7;
const _errs79 = errors;
if(data23 !== null){
const err53 = {instancePath:instancePath+"/source",schemaPath:"#/properties/source/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err53];
}
else {
vErrors.push(err53);
}
errors++;
}
var _valid7 = _errs79 === errors;
valid26 = valid26 || _valid7;
if(!valid26){
const err54 = {instancePath:instancePath+"/source",schemaPath:"#/properties/source/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err54];
}
else {
vErrors.push(err54);
}
errors++;
}
else {
errors = _errs77;
if(vErrors !== null){
if(_errs77){
vErrors.length = _errs77;
}
else {
vErrors = null;
}
}
}
}
if(data.metric !== undefined){
if(!(validate25(data.metric, {instancePath:instancePath+"/metric",parentData:data,parentDataProperty:"metric",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate25.errors : vErrors.concat(validate25.errors);
errors = vErrors.length;
}
}
if(data.secondary_metrics !== undefined){
let data25 = data.secondary_metrics;
if(Array.isArray(data25)){
const len4 = data25.length;
for(let i4=0; i4<len4; i4++){
if(!(validate25(data25[i4], {instancePath:instancePath+"/secondary_metrics/" + i4,parentData:data25,parentDataProperty:i4,rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate25.errors : vErrors.concat(validate25.errors);
errors = vErrors.length;
}
}
}
else {
const err55 = {instancePath:instancePath+"/secondary_metrics",schemaPath:"#/properties/secondary_metrics/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err55];
}
else {
vErrors.push(err55);
}
errors++;
}
}
if(data.counts !== undefined){
let data27 = data.counts;
if(data27 && typeof data27 == "object" && !Array.isArray(data27)){
for(const key2 in data27){
let data28 = data27[key2];
if(!((typeof data28 == "number") && (!(data28 % 1) && !isNaN(data28)))){
const err56 = {instancePath:instancePath+"/counts/" + key2.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/properties/counts/additionalProperties/type",keyword:"type",params:{type: "integer"},message:"must be integer"};
if(vErrors === null){
vErrors = [err56];
}
else {
vErrors.push(err56);
}
errors++;
}
}
}
else {
const err57 = {instancePath:instancePath+"/counts",schemaPath:"#/properties/counts/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err57];
}
else {
vErrors.push(err57);
}
errors++;
}
}
if(data.items !== undefined){
let data29 = data.items;
if(Array.isArray(data29)){
const len5 = data29.length;
for(let i5=0; i5<len5; i5++){
let data30 = data29[i5];
if(data30 && typeof data30 == "object" && !Array.isArray(data30)){
if(data30.id === undefined){
const err58 = {instancePath:instancePath+"/items/" + i5,schemaPath:"#/$defs/Item/required",keyword:"required",params:{missingProperty: "id"},message:"must have required property '"+"id"+"'"};
if(vErrors === null){
vErrors = [err58];
}
else {
vErrors.push(err58);
}
errors++;
}
if(data30.kind === undefined){
const err59 = {instancePath:instancePath+"/items/" + i5,schemaPath:"#/$defs/Item/required",keyword:"required",params:{missingProperty: "kind"},message:"must have required property '"+"kind"+"'"};
if(vErrors === null){
vErrors = [err59];
}
else {
vErrors.push(err59);
}
errors++;
}
if(data30.state === undefined){
const err60 = {instancePath:instancePath+"/items/" + i5,schemaPath:"#/$defs/Item/required",keyword:"required",params:{missingProperty: "state"},message:"must have required property '"+"state"+"'"};
if(vErrors === null){
vErrors = [err60];
}
else {
vErrors.push(err60);
}
errors++;
}
for(const key3 in data30){
if(!(func1.call(schema45.properties, key3))){
const err61 = {instancePath:instancePath+"/items/" + i5,schemaPath:"#/$defs/Item/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key3},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err61];
}
else {
vErrors.push(err61);
}
errors++;
}
}
if(data30.id !== undefined){
if(typeof data30.id !== "string"){
const err62 = {instancePath:instancePath+"/items/" + i5+"/id",schemaPath:"#/$defs/Item/properties/id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err62];
}
else {
vErrors.push(err62);
}
errors++;
}
}
if(data30.kind !== undefined){
let data32 = data30.kind;
if(typeof data32 !== "string"){
const err63 = {instancePath:instancePath+"/items/" + i5+"/kind",schemaPath:"#/$defs/Item/properties/kind/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err63];
}
else {
vErrors.push(err63);
}
errors++;
}
if(!(((((data32 === "criterio") || (data32 === "requisito")) || (data32 === "teste")) || (data32 === "mutante")) || (data32 === "alerta"))){
const err64 = {instancePath:instancePath+"/items/" + i5+"/kind",schemaPath:"#/$defs/Item/properties/kind/enum",keyword:"enum",params:{allowedValues: schema45.properties.kind.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err64];
}
else {
vErrors.push(err64);
}
errors++;
}
}
if(data30.state !== undefined){
if(typeof data30.state !== "string"){
const err65 = {instancePath:instancePath+"/items/" + i5+"/state",schemaPath:"#/$defs/Item/properties/state/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err65];
}
else {
vErrors.push(err65);
}
errors++;
}
}
if(data30.origin !== undefined){
let data34 = data30.origin;
const _errs103 = errors;
let valid34 = false;
const _errs104 = errors;
if(typeof data34 !== "string"){
const err66 = {instancePath:instancePath+"/items/" + i5+"/origin",schemaPath:"#/$defs/Item/properties/origin/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err66];
}
else {
vErrors.push(err66);
}
errors++;
}
var _valid8 = _errs104 === errors;
valid34 = valid34 || _valid8;
const _errs106 = errors;
if(data34 !== null){
const err67 = {instancePath:instancePath+"/items/" + i5+"/origin",schemaPath:"#/$defs/Item/properties/origin/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err67];
}
else {
vErrors.push(err67);
}
errors++;
}
var _valid8 = _errs106 === errors;
valid34 = valid34 || _valid8;
if(!valid34){
const err68 = {instancePath:instancePath+"/items/" + i5+"/origin",schemaPath:"#/$defs/Item/properties/origin/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err68];
}
else {
vErrors.push(err68);
}
errors++;
}
else {
errors = _errs103;
if(vErrors !== null){
if(_errs103){
vErrors.length = _errs103;
}
else {
vErrors = null;
}
}
}
}
if(data30.evidence_level !== undefined){
let data35 = data30.evidence_level;
const _errs109 = errors;
let valid35 = false;
const _errs110 = errors;
if(typeof data35 !== "string"){
const err69 = {instancePath:instancePath+"/items/" + i5+"/evidence_level",schemaPath:"#/$defs/Item/properties/evidence_level/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err69];
}
else {
vErrors.push(err69);
}
errors++;
}
if(!((data35 === "experimental") || (data35 === "revisada"))){
const err70 = {instancePath:instancePath+"/items/" + i5+"/evidence_level",schemaPath:"#/$defs/Item/properties/evidence_level/anyOf/0/enum",keyword:"enum",params:{allowedValues: schema45.properties.evidence_level.anyOf[0].enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err70];
}
else {
vErrors.push(err70);
}
errors++;
}
var _valid9 = _errs110 === errors;
valid35 = valid35 || _valid9;
const _errs112 = errors;
if(data35 !== null){
const err71 = {instancePath:instancePath+"/items/" + i5+"/evidence_level",schemaPath:"#/$defs/Item/properties/evidence_level/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err71];
}
else {
vErrors.push(err71);
}
errors++;
}
var _valid9 = _errs112 === errors;
valid35 = valid35 || _valid9;
if(!valid35){
const err72 = {instancePath:instancePath+"/items/" + i5+"/evidence_level",schemaPath:"#/$defs/Item/properties/evidence_level/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err72];
}
else {
vErrors.push(err72);
}
errors++;
}
else {
errors = _errs109;
if(vErrors !== null){
if(_errs109){
vErrors.length = _errs109;
}
else {
vErrors = null;
}
}
}
}
if(data30.probable_origin !== undefined){
let data36 = data30.probable_origin;
const _errs115 = errors;
let valid36 = false;
const _errs116 = errors;
if(typeof data36 !== "string"){
const err73 = {instancePath:instancePath+"/items/" + i5+"/probable_origin",schemaPath:"#/$defs/Item/properties/probable_origin/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err73];
}
else {
vErrors.push(err73);
}
errors++;
}
var _valid10 = _errs116 === errors;
valid36 = valid36 || _valid10;
const _errs118 = errors;
if(data36 !== null){
const err74 = {instancePath:instancePath+"/items/" + i5+"/probable_origin",schemaPath:"#/$defs/Item/properties/probable_origin/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err74];
}
else {
vErrors.push(err74);
}
errors++;
}
var _valid10 = _errs118 === errors;
valid36 = valid36 || _valid10;
if(!valid36){
const err75 = {instancePath:instancePath+"/items/" + i5+"/probable_origin",schemaPath:"#/$defs/Item/properties/probable_origin/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err75];
}
else {
vErrors.push(err75);
}
errors++;
}
else {
errors = _errs115;
if(vErrors !== null){
if(_errs115){
vErrors.length = _errs115;
}
else {
vErrors = null;
}
}
}
}
if(data30.confirmed_origin !== undefined){
let data37 = data30.confirmed_origin;
const _errs121 = errors;
let valid37 = false;
const _errs122 = errors;
if(typeof data37 !== "string"){
const err76 = {instancePath:instancePath+"/items/" + i5+"/confirmed_origin",schemaPath:"#/$defs/Item/properties/confirmed_origin/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err76];
}
else {
vErrors.push(err76);
}
errors++;
}
var _valid11 = _errs122 === errors;
valid37 = valid37 || _valid11;
const _errs124 = errors;
if(data37 !== null){
const err77 = {instancePath:instancePath+"/items/" + i5+"/confirmed_origin",schemaPath:"#/$defs/Item/properties/confirmed_origin/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err77];
}
else {
vErrors.push(err77);
}
errors++;
}
var _valid11 = _errs124 === errors;
valid37 = valid37 || _valid11;
if(!valid37){
const err78 = {instancePath:instancePath+"/items/" + i5+"/confirmed_origin",schemaPath:"#/$defs/Item/properties/confirmed_origin/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err78];
}
else {
vErrors.push(err78);
}
errors++;
}
else {
errors = _errs121;
if(vErrors !== null){
if(_errs121){
vErrors.length = _errs121;
}
else {
vErrors = null;
}
}
}
}
if(data30.inferred_fields !== undefined){
let data38 = data30.inferred_fields;
if(Array.isArray(data38)){
const len6 = data38.length;
for(let i6=0; i6<len6; i6++){
if(typeof data38[i6] !== "string"){
const err79 = {instancePath:instancePath+"/items/" + i5+"/inferred_fields/" + i6,schemaPath:"#/$defs/Item/properties/inferred_fields/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err79];
}
else {
vErrors.push(err79);
}
errors++;
}
}
}
else {
const err80 = {instancePath:instancePath+"/items/" + i5+"/inferred_fields",schemaPath:"#/$defs/Item/properties/inferred_fields/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err80];
}
else {
vErrors.push(err80);
}
errors++;
}
}
if(data30.equivalence_claim_pending !== undefined){
let data40 = data30.equivalence_claim_pending;
const _errs131 = errors;
let valid40 = false;
const _errs132 = errors;
if(typeof data40 !== "boolean"){
const err81 = {instancePath:instancePath+"/items/" + i5+"/equivalence_claim_pending",schemaPath:"#/$defs/Item/properties/equivalence_claim_pending/anyOf/0/type",keyword:"type",params:{type: "boolean"},message:"must be boolean"};
if(vErrors === null){
vErrors = [err81];
}
else {
vErrors.push(err81);
}
errors++;
}
var _valid12 = _errs132 === errors;
valid40 = valid40 || _valid12;
const _errs134 = errors;
if(data40 !== null){
const err82 = {instancePath:instancePath+"/items/" + i5+"/equivalence_claim_pending",schemaPath:"#/$defs/Item/properties/equivalence_claim_pending/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err82];
}
else {
vErrors.push(err82);
}
errors++;
}
var _valid12 = _errs134 === errors;
valid40 = valid40 || _valid12;
if(!valid40){
const err83 = {instancePath:instancePath+"/items/" + i5+"/equivalence_claim_pending",schemaPath:"#/$defs/Item/properties/equivalence_claim_pending/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err83];
}
else {
vErrors.push(err83);
}
errors++;
}
else {
errors = _errs131;
if(vErrors !== null){
if(_errs131){
vErrors.length = _errs131;
}
else {
vErrors = null;
}
}
}
}
if(data30.reasons !== undefined){
let data41 = data30.reasons;
if(Array.isArray(data41)){
const len7 = data41.length;
for(let i7=0; i7<len7; i7++){
if(typeof data41[i7] !== "string"){
const err84 = {instancePath:instancePath+"/items/" + i5+"/reasons/" + i7,schemaPath:"#/$defs/Item/properties/reasons/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err84];
}
else {
vErrors.push(err84);
}
errors++;
}
}
}
else {
const err85 = {instancePath:instancePath+"/items/" + i5+"/reasons",schemaPath:"#/$defs/Item/properties/reasons/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err85];
}
else {
vErrors.push(err85);
}
errors++;
}
}
if(data30.limitations !== undefined){
let data43 = data30.limitations;
if(Array.isArray(data43)){
const len8 = data43.length;
for(let i8=0; i8<len8; i8++){
if(typeof data43[i8] !== "string"){
const err86 = {instancePath:instancePath+"/items/" + i5+"/limitations/" + i8,schemaPath:"#/$defs/Item/properties/limitations/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err86];
}
else {
vErrors.push(err86);
}
errors++;
}
}
}
else {
const err87 = {instancePath:instancePath+"/items/" + i5+"/limitations",schemaPath:"#/$defs/Item/properties/limitations/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err87];
}
else {
vErrors.push(err87);
}
errors++;
}
}
if(data30.evidence !== undefined){
let data45 = data30.evidence;
if(Array.isArray(data45)){
const len9 = data45.length;
for(let i9=0; i9<len9; i9++){
if(typeof data45[i9] !== "string"){
const err88 = {instancePath:instancePath+"/items/" + i5+"/evidence/" + i9,schemaPath:"#/$defs/Item/properties/evidence/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err88];
}
else {
vErrors.push(err88);
}
errors++;
}
}
}
else {
const err89 = {instancePath:instancePath+"/items/" + i5+"/evidence",schemaPath:"#/$defs/Item/properties/evidence/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err89];
}
else {
vErrors.push(err89);
}
errors++;
}
}
}
else {
const err90 = {instancePath:instancePath+"/items/" + i5,schemaPath:"#/$defs/Item/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err90];
}
else {
vErrors.push(err90);
}
errors++;
}
}
}
else {
const err91 = {instancePath:instancePath+"/items",schemaPath:"#/properties/items/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err91];
}
else {
vErrors.push(err91);
}
errors++;
}
}
if(data.reasons !== undefined){
let data47 = data.reasons;
if(Array.isArray(data47)){
const len10 = data47.length;
for(let i10=0; i10<len10; i10++){
let data48 = data47[i10];
if(data48 && typeof data48 == "object" && !Array.isArray(data48)){
if(data48.code === undefined){
const err92 = {instancePath:instancePath+"/reasons/" + i10,schemaPath:"#/$defs/Reason/required",keyword:"required",params:{missingProperty: "code"},message:"must have required property '"+"code"+"'"};
if(vErrors === null){
vErrors = [err92];
}
else {
vErrors.push(err92);
}
errors++;
}
if(data48.message === undefined){
const err93 = {instancePath:instancePath+"/reasons/" + i10,schemaPath:"#/$defs/Reason/required",keyword:"required",params:{missingProperty: "message"},message:"must have required property '"+"message"+"'"};
if(vErrors === null){
vErrors = [err93];
}
else {
vErrors.push(err93);
}
errors++;
}
for(const key4 in data48){
if(!((((key4 === "code") || (key4 === "message")) || (key4 === "items")) || (key4 === "evidence"))){
const err94 = {instancePath:instancePath+"/reasons/" + i10,schemaPath:"#/$defs/Reason/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key4},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err94];
}
else {
vErrors.push(err94);
}
errors++;
}
}
if(data48.code !== undefined){
if(typeof data48.code !== "string"){
const err95 = {instancePath:instancePath+"/reasons/" + i10+"/code",schemaPath:"#/$defs/Reason/properties/code/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err95];
}
else {
vErrors.push(err95);
}
errors++;
}
}
if(data48.message !== undefined){
if(typeof data48.message !== "string"){
const err96 = {instancePath:instancePath+"/reasons/" + i10+"/message",schemaPath:"#/$defs/Reason/properties/message/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err96];
}
else {
vErrors.push(err96);
}
errors++;
}
}
if(data48.items !== undefined){
let data51 = data48.items;
if(Array.isArray(data51)){
const len11 = data51.length;
for(let i11=0; i11<len11; i11++){
if(typeof data51[i11] !== "string"){
const err97 = {instancePath:instancePath+"/reasons/" + i10+"/items/" + i11,schemaPath:"#/$defs/Reason/properties/items/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err97];
}
else {
vErrors.push(err97);
}
errors++;
}
}
}
else {
const err98 = {instancePath:instancePath+"/reasons/" + i10+"/items",schemaPath:"#/$defs/Reason/properties/items/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err98];
}
else {
vErrors.push(err98);
}
errors++;
}
}
if(data48.evidence !== undefined){
let data53 = data48.evidence;
if(Array.isArray(data53)){
const len12 = data53.length;
for(let i12=0; i12<len12; i12++){
if(typeof data53[i12] !== "string"){
const err99 = {instancePath:instancePath+"/reasons/" + i10+"/evidence/" + i12,schemaPath:"#/$defs/Reason/properties/evidence/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err99];
}
else {
vErrors.push(err99);
}
errors++;
}
}
}
else {
const err100 = {instancePath:instancePath+"/reasons/" + i10+"/evidence",schemaPath:"#/$defs/Reason/properties/evidence/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err100];
}
else {
vErrors.push(err100);
}
errors++;
}
}
}
else {
const err101 = {instancePath:instancePath+"/reasons/" + i10,schemaPath:"#/$defs/Reason/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err101];
}
else {
vErrors.push(err101);
}
errors++;
}
}
}
else {
const err102 = {instancePath:instancePath+"/reasons",schemaPath:"#/properties/reasons/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err102];
}
else {
vErrors.push(err102);
}
errors++;
}
}
if(data.limitations !== undefined){
let data55 = data.limitations;
if(Array.isArray(data55)){
const len13 = data55.length;
for(let i13=0; i13<len13; i13++){
if(typeof data55[i13] !== "string"){
const err103 = {instancePath:instancePath+"/limitations/" + i13,schemaPath:"#/properties/limitations/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err103];
}
else {
vErrors.push(err103);
}
errors++;
}
}
}
else {
const err104 = {instancePath:instancePath+"/limitations",schemaPath:"#/properties/limitations/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err104];
}
else {
vErrors.push(err104);
}
errors++;
}
}
if(data.latest_attempt !== undefined){
let data57 = data.latest_attempt;
const _errs171 = errors;
let valid57 = false;
const _errs172 = errors;
if(data57 && typeof data57 == "object" && !Array.isArray(data57)){
if(data57.run_id === undefined){
const err105 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/$defs/LatestAttempt/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err105];
}
else {
vErrors.push(err105);
}
errors++;
}
if(data57.finished_at === undefined){
const err106 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/$defs/LatestAttempt/required",keyword:"required",params:{missingProperty: "finished_at"},message:"must have required property '"+"finished_at"+"'"};
if(vErrors === null){
vErrors = [err106];
}
else {
vErrors.push(err106);
}
errors++;
}
if(data57.run_status === undefined){
const err107 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/$defs/LatestAttempt/required",keyword:"required",params:{missingProperty: "run_status"},message:"must have required property '"+"run_status"+"'"};
if(vErrors === null){
vErrors = [err107];
}
else {
vErrors.push(err107);
}
errors++;
}
if(data57.artifact_availability === undefined){
const err108 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/$defs/LatestAttempt/required",keyword:"required",params:{missingProperty: "artifact_availability"},message:"must have required property '"+"artifact_availability"+"'"};
if(vErrors === null){
vErrors = [err108];
}
else {
vErrors.push(err108);
}
errors++;
}
for(const key5 in data57){
if(!(((((key5 === "run_id") || (key5 === "finished_at")) || (key5 === "run_status")) || (key5 === "artifact_availability")) || (key5 === "mismatched_inputs"))){
const err109 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/$defs/LatestAttempt/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key5},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err109];
}
else {
vErrors.push(err109);
}
errors++;
}
}
if(data57.run_id !== undefined){
if(typeof data57.run_id !== "string"){
const err110 = {instancePath:instancePath+"/latest_attempt/run_id",schemaPath:"#/$defs/LatestAttempt/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err110];
}
else {
vErrors.push(err110);
}
errors++;
}
}
if(data57.finished_at !== undefined){
let data59 = data57.finished_at;
const _errs179 = errors;
let valid60 = false;
const _errs180 = errors;
if(typeof data59 !== "string"){
const err111 = {instancePath:instancePath+"/latest_attempt/finished_at",schemaPath:"#/$defs/LatestAttempt/properties/finished_at/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err111];
}
else {
vErrors.push(err111);
}
errors++;
}
var _valid14 = _errs180 === errors;
valid60 = valid60 || _valid14;
const _errs182 = errors;
if(data59 !== null){
const err112 = {instancePath:instancePath+"/latest_attempt/finished_at",schemaPath:"#/$defs/LatestAttempt/properties/finished_at/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err112];
}
else {
vErrors.push(err112);
}
errors++;
}
var _valid14 = _errs182 === errors;
valid60 = valid60 || _valid14;
if(!valid60){
const err113 = {instancePath:instancePath+"/latest_attempt/finished_at",schemaPath:"#/$defs/LatestAttempt/properties/finished_at/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err113];
}
else {
vErrors.push(err113);
}
errors++;
}
else {
errors = _errs179;
if(vErrors !== null){
if(_errs179){
vErrors.length = _errs179;
}
else {
vErrors = null;
}
}
}
}
if(data57.run_status !== undefined){
let data60 = data57.run_status;
if(typeof data60 !== "string"){
const err114 = {instancePath:instancePath+"/latest_attempt/run_status",schemaPath:"#/$defs/LatestAttempt/properties/run_status/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err114];
}
else {
vErrors.push(err114);
}
errors++;
}
if(!((data60 === "completa") || (data60 === "incompleta"))){
const err115 = {instancePath:instancePath+"/latest_attempt/run_status",schemaPath:"#/$defs/LatestAttempt/properties/run_status/enum",keyword:"enum",params:{allowedValues: schema47.properties.run_status.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err115];
}
else {
vErrors.push(err115);
}
errors++;
}
}
if(data57.artifact_availability !== undefined){
let data61 = data57.artifact_availability;
if(typeof data61 !== "string"){
const err116 = {instancePath:instancePath+"/latest_attempt/artifact_availability",schemaPath:"#/$defs/LatestAttempt/properties/artifact_availability/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err116];
}
else {
vErrors.push(err116);
}
errors++;
}
if(!((((data61 === "disponivel") || (data61 === "ausente")) || (data61 === "incompleto")) || (data61 === "invalido"))){
const err117 = {instancePath:instancePath+"/latest_attempt/artifact_availability",schemaPath:"#/$defs/LatestAttempt/properties/artifact_availability/enum",keyword:"enum",params:{allowedValues: schema47.properties.artifact_availability.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err117];
}
else {
vErrors.push(err117);
}
errors++;
}
}
if(data57.mismatched_inputs !== undefined){
let data62 = data57.mismatched_inputs;
if(Array.isArray(data62)){
const len14 = data62.length;
for(let i14=0; i14<len14; i14++){
if(typeof data62[i14] !== "string"){
const err118 = {instancePath:instancePath+"/latest_attempt/mismatched_inputs/" + i14,schemaPath:"#/$defs/LatestAttempt/properties/mismatched_inputs/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err118];
}
else {
vErrors.push(err118);
}
errors++;
}
}
}
else {
const err119 = {instancePath:instancePath+"/latest_attempt/mismatched_inputs",schemaPath:"#/$defs/LatestAttempt/properties/mismatched_inputs/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err119];
}
else {
vErrors.push(err119);
}
errors++;
}
}
}
else {
const err120 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/$defs/LatestAttempt/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err120];
}
else {
vErrors.push(err120);
}
errors++;
}
var _valid13 = _errs172 === errors;
valid57 = valid57 || _valid13;
const _errs192 = errors;
if(data57 !== null){
const err121 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/properties/latest_attempt/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err121];
}
else {
vErrors.push(err121);
}
errors++;
}
var _valid13 = _errs192 === errors;
valid57 = valid57 || _valid13;
if(!valid57){
const err122 = {instancePath:instancePath+"/latest_attempt",schemaPath:"#/properties/latest_attempt/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err122];
}
else {
vErrors.push(err122);
}
errors++;
}
else {
errors = _errs171;
if(vErrors !== null){
if(_errs171){
vErrors.length = _errs171;
}
else {
vErrors = null;
}
}
}
}
if(data.critical_history !== undefined){
let data64 = data.critical_history;
if(Array.isArray(data64)){
const len15 = data64.length;
for(let i15=0; i15<len15; i15++){
if(!(validate28(data64[i15], {instancePath:instancePath+"/critical_history/" + i15,parentData:data64,parentDataProperty:i15,rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate28.errors : vErrors.concat(validate28.errors);
errors = vErrors.length;
}
}
}
else {
const err123 = {instancePath:instancePath+"/critical_history",schemaPath:"#/properties/critical_history/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err123];
}
else {
vErrors.push(err123);
}
errors++;
}
}
if(data.gate !== undefined){
let data66 = data.gate;
const _errs198 = errors;
let valid65 = false;
const _errs199 = errors;
if(!(validate30(data66, {instancePath:instancePath+"/gate",parentData:data,parentDataProperty:"gate",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate30.errors : vErrors.concat(validate30.errors);
errors = vErrors.length;
}
var _valid15 = _errs199 === errors;
valid65 = valid65 || _valid15;
const _errs200 = errors;
if(data66 !== null){
const err124 = {instancePath:instancePath+"/gate",schemaPath:"#/properties/gate/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err124];
}
else {
vErrors.push(err124);
}
errors++;
}
var _valid15 = _errs200 === errors;
valid65 = valid65 || _valid15;
if(!valid65){
const err125 = {instancePath:instancePath+"/gate",schemaPath:"#/properties/gate/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err125];
}
else {
vErrors.push(err125);
}
errors++;
}
else {
errors = _errs198;
if(vErrors !== null){
if(_errs198){
vErrors.length = _errs198;
}
else {
vErrors = null;
}
}
}
}
}
else {
const err126 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err126];
}
else {
vErrors.push(err126);
}
errors++;
}
validate22.errors = vErrors;
return errors === 0;
}
validate22.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};


function validate21(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate21.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.specification_quality === undefined){
const err0 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "specification_quality"},message:"must have required property '"+"specification_quality"+"'"};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
if(data.requirement_coverage === undefined){
const err1 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "requirement_coverage"},message:"must have required property '"+"requirement_coverage"+"'"};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
if(data.specification_compliance === undefined){
const err2 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "specification_compliance"},message:"must have required property '"+"specification_compliance"+"'"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
if(data.test_pass_rate === undefined){
const err3 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "test_pass_rate"},message:"must have required property '"+"test_pass_rate"+"'"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
if(data.code_mutation_score === undefined){
const err4 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "code_mutation_score"},message:"must have required property '"+"code_mutation_score"+"'"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
if(data.specification_mutation_score === undefined){
const err5 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "specification_mutation_score"},message:"must have required property '"+"specification_mutation_score"+"'"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
if(data.quality_gate === undefined){
const err6 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "quality_gate"},message:"must have required property '"+"quality_gate"+"'"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
for(const key0 in data){
if(!(((((((key0 === "specification_quality") || (key0 === "requirement_coverage")) || (key0 === "specification_compliance")) || (key0 === "test_pass_rate")) || (key0 === "code_mutation_score")) || (key0 === "specification_mutation_score")) || (key0 === "quality_gate"))){
const err7 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
}
if(data.specification_quality !== undefined){
if(!(validate22(data.specification_quality, {instancePath:instancePath+"/specification_quality",parentData:data,parentDataProperty:"specification_quality",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
errors = vErrors.length;
}
}
if(data.requirement_coverage !== undefined){
if(!(validate22(data.requirement_coverage, {instancePath:instancePath+"/requirement_coverage",parentData:data,parentDataProperty:"requirement_coverage",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
errors = vErrors.length;
}
}
if(data.specification_compliance !== undefined){
if(!(validate22(data.specification_compliance, {instancePath:instancePath+"/specification_compliance",parentData:data,parentDataProperty:"specification_compliance",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
errors = vErrors.length;
}
}
if(data.test_pass_rate !== undefined){
if(!(validate22(data.test_pass_rate, {instancePath:instancePath+"/test_pass_rate",parentData:data,parentDataProperty:"test_pass_rate",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
errors = vErrors.length;
}
}
if(data.code_mutation_score !== undefined){
if(!(validate22(data.code_mutation_score, {instancePath:instancePath+"/code_mutation_score",parentData:data,parentDataProperty:"code_mutation_score",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
errors = vErrors.length;
}
}
if(data.specification_mutation_score !== undefined){
if(!(validate22(data.specification_mutation_score, {instancePath:instancePath+"/specification_mutation_score",parentData:data,parentDataProperty:"specification_mutation_score",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
errors = vErrors.length;
}
}
if(data.quality_gate !== undefined){
if(!(validate22(data.quality_gate, {instancePath:instancePath+"/quality_gate",parentData:data,parentDataProperty:"quality_gate",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
errors = vErrors.length;
}
}
}
else {
const err8 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
validate21.errors = vErrors;
return errors === 0;
}
validate21.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};

const schema52 = {"additionalProperties":false,"properties":{"temporal":{"$ref":"#/$defs/Temporal"},"completeness":{"$ref":"#/$defs/Completeness"},"quality":{"$ref":"#/$defs/QualitySummary"},"newer_failed_attempts":{"items":{"$ref":"#/$defs/Attempt"},"title":"Newer Failed Attempts","type":"array"}},"required":["temporal","completeness","quality","newer_failed_attempts"],"title":"Snapshot","type":"object"};
const schema53 = {"additionalProperties":false,"properties":{"consistent":{"title":"Consistent","type":"boolean"},"stale":{"items":{"type":"string"},"title":"Stale","type":"array"}},"required":["consistent","stale"],"title":"Temporal","type":"object"};
const schema54 = {"additionalProperties":false,"properties":{"complete":{"title":"Complete","type":"boolean"},"missing":{"items":{"type":"string"},"title":"Missing","type":"array"},"incomplete":{"items":{"type":"string"},"title":"Incomplete","type":"array"},"invalid":{"items":{"type":"string"},"title":"Invalid","type":"array"}},"required":["complete","missing","incomplete","invalid"],"title":"Completeness","type":"object"};
const schema57 = {"additionalProperties":false,"properties":{"indicator":{"title":"Indicator","type":"string"},"run_id":{"title":"Run Id","type":"string"}},"required":["indicator","run_id"],"title":"Attempt","type":"object"};
const schema55 = {"additionalProperties":false,"properties":{"counts":{"additionalProperties":{"type":"integer"},"title":"Counts","type":"object"},"unresolved_critical":{"items":{"$ref":"#/$defs/UnresolvedCritical"},"title":"Unresolved Critical","type":"array"}},"required":["counts","unresolved_critical"],"title":"QualitySummary","type":"object"};
const schema56 = {"additionalProperties":false,"properties":{"indicator":{"title":"Indicator","type":"string"},"run_id":{"title":"Run Id","type":"string"},"items":{"items":{"type":"string"},"title":"Items","type":"array"}},"required":["indicator","run_id","items"],"title":"UnresolvedCritical","type":"object"};

function validate41(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate41.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.counts === undefined){
const err0 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "counts"},message:"must have required property '"+"counts"+"'"};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
if(data.unresolved_critical === undefined){
const err1 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "unresolved_critical"},message:"must have required property '"+"unresolved_critical"+"'"};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
for(const key0 in data){
if(!((key0 === "counts") || (key0 === "unresolved_critical"))){
const err2 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
}
if(data.counts !== undefined){
let data0 = data.counts;
if(data0 && typeof data0 == "object" && !Array.isArray(data0)){
for(const key1 in data0){
let data1 = data0[key1];
if(!((typeof data1 == "number") && (!(data1 % 1) && !isNaN(data1)))){
const err3 = {instancePath:instancePath+"/counts/" + key1.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/properties/counts/additionalProperties/type",keyword:"type",params:{type: "integer"},message:"must be integer"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
}
}
else {
const err4 = {instancePath:instancePath+"/counts",schemaPath:"#/properties/counts/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
}
if(data.unresolved_critical !== undefined){
let data2 = data.unresolved_critical;
if(Array.isArray(data2)){
const len0 = data2.length;
for(let i0=0; i0<len0; i0++){
let data3 = data2[i0];
if(data3 && typeof data3 == "object" && !Array.isArray(data3)){
if(data3.indicator === undefined){
const err5 = {instancePath:instancePath+"/unresolved_critical/" + i0,schemaPath:"#/$defs/UnresolvedCritical/required",keyword:"required",params:{missingProperty: "indicator"},message:"must have required property '"+"indicator"+"'"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
if(data3.run_id === undefined){
const err6 = {instancePath:instancePath+"/unresolved_critical/" + i0,schemaPath:"#/$defs/UnresolvedCritical/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
if(data3.items === undefined){
const err7 = {instancePath:instancePath+"/unresolved_critical/" + i0,schemaPath:"#/$defs/UnresolvedCritical/required",keyword:"required",params:{missingProperty: "items"},message:"must have required property '"+"items"+"'"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
for(const key2 in data3){
if(!(((key2 === "indicator") || (key2 === "run_id")) || (key2 === "items"))){
const err8 = {instancePath:instancePath+"/unresolved_critical/" + i0,schemaPath:"#/$defs/UnresolvedCritical/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key2},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
}
if(data3.indicator !== undefined){
if(typeof data3.indicator !== "string"){
const err9 = {instancePath:instancePath+"/unresolved_critical/" + i0+"/indicator",schemaPath:"#/$defs/UnresolvedCritical/properties/indicator/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
}
if(data3.run_id !== undefined){
if(typeof data3.run_id !== "string"){
const err10 = {instancePath:instancePath+"/unresolved_critical/" + i0+"/run_id",schemaPath:"#/$defs/UnresolvedCritical/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
}
if(data3.items !== undefined){
let data6 = data3.items;
if(Array.isArray(data6)){
const len1 = data6.length;
for(let i1=0; i1<len1; i1++){
if(typeof data6[i1] !== "string"){
const err11 = {instancePath:instancePath+"/unresolved_critical/" + i0+"/items/" + i1,schemaPath:"#/$defs/UnresolvedCritical/properties/items/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
}
}
else {
const err12 = {instancePath:instancePath+"/unresolved_critical/" + i0+"/items",schemaPath:"#/$defs/UnresolvedCritical/properties/items/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
}
}
else {
const err13 = {instancePath:instancePath+"/unresolved_critical/" + i0,schemaPath:"#/$defs/UnresolvedCritical/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
}
}
else {
const err14 = {instancePath:instancePath+"/unresolved_critical",schemaPath:"#/properties/unresolved_critical/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
}
}
else {
const err15 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
validate41.errors = vErrors;
return errors === 0;
}
validate41.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};


function validate40(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
let vErrors = null;
let errors = 0;
const evaluated0 = validate40.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.temporal === undefined){
const err0 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "temporal"},message:"must have required property '"+"temporal"+"'"};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
if(data.completeness === undefined){
const err1 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "completeness"},message:"must have required property '"+"completeness"+"'"};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
if(data.quality === undefined){
const err2 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "quality"},message:"must have required property '"+"quality"+"'"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
if(data.newer_failed_attempts === undefined){
const err3 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "newer_failed_attempts"},message:"must have required property '"+"newer_failed_attempts"+"'"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
for(const key0 in data){
if(!((((key0 === "temporal") || (key0 === "completeness")) || (key0 === "quality")) || (key0 === "newer_failed_attempts"))){
const err4 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
}
if(data.temporal !== undefined){
let data0 = data.temporal;
if(data0 && typeof data0 == "object" && !Array.isArray(data0)){
if(data0.consistent === undefined){
const err5 = {instancePath:instancePath+"/temporal",schemaPath:"#/$defs/Temporal/required",keyword:"required",params:{missingProperty: "consistent"},message:"must have required property '"+"consistent"+"'"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
if(data0.stale === undefined){
const err6 = {instancePath:instancePath+"/temporal",schemaPath:"#/$defs/Temporal/required",keyword:"required",params:{missingProperty: "stale"},message:"must have required property '"+"stale"+"'"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
for(const key1 in data0){
if(!((key1 === "consistent") || (key1 === "stale"))){
const err7 = {instancePath:instancePath+"/temporal",schemaPath:"#/$defs/Temporal/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key1},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
}
if(data0.consistent !== undefined){
if(typeof data0.consistent !== "boolean"){
const err8 = {instancePath:instancePath+"/temporal/consistent",schemaPath:"#/$defs/Temporal/properties/consistent/type",keyword:"type",params:{type: "boolean"},message:"must be boolean"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
}
if(data0.stale !== undefined){
let data2 = data0.stale;
if(Array.isArray(data2)){
const len0 = data2.length;
for(let i0=0; i0<len0; i0++){
if(typeof data2[i0] !== "string"){
const err9 = {instancePath:instancePath+"/temporal/stale/" + i0,schemaPath:"#/$defs/Temporal/properties/stale/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
}
}
else {
const err10 = {instancePath:instancePath+"/temporal/stale",schemaPath:"#/$defs/Temporal/properties/stale/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
}
}
else {
const err11 = {instancePath:instancePath+"/temporal",schemaPath:"#/$defs/Temporal/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
}
if(data.completeness !== undefined){
let data4 = data.completeness;
if(data4 && typeof data4 == "object" && !Array.isArray(data4)){
if(data4.complete === undefined){
const err12 = {instancePath:instancePath+"/completeness",schemaPath:"#/$defs/Completeness/required",keyword:"required",params:{missingProperty: "complete"},message:"must have required property '"+"complete"+"'"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
if(data4.missing === undefined){
const err13 = {instancePath:instancePath+"/completeness",schemaPath:"#/$defs/Completeness/required",keyword:"required",params:{missingProperty: "missing"},message:"must have required property '"+"missing"+"'"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
if(data4.incomplete === undefined){
const err14 = {instancePath:instancePath+"/completeness",schemaPath:"#/$defs/Completeness/required",keyword:"required",params:{missingProperty: "incomplete"},message:"must have required property '"+"incomplete"+"'"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
if(data4.invalid === undefined){
const err15 = {instancePath:instancePath+"/completeness",schemaPath:"#/$defs/Completeness/required",keyword:"required",params:{missingProperty: "invalid"},message:"must have required property '"+"invalid"+"'"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
for(const key2 in data4){
if(!((((key2 === "complete") || (key2 === "missing")) || (key2 === "incomplete")) || (key2 === "invalid"))){
const err16 = {instancePath:instancePath+"/completeness",schemaPath:"#/$defs/Completeness/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key2},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err16];
}
else {
vErrors.push(err16);
}
errors++;
}
}
if(data4.complete !== undefined){
if(typeof data4.complete !== "boolean"){
const err17 = {instancePath:instancePath+"/completeness/complete",schemaPath:"#/$defs/Completeness/properties/complete/type",keyword:"type",params:{type: "boolean"},message:"must be boolean"};
if(vErrors === null){
vErrors = [err17];
}
else {
vErrors.push(err17);
}
errors++;
}
}
if(data4.missing !== undefined){
let data6 = data4.missing;
if(Array.isArray(data6)){
const len1 = data6.length;
for(let i1=0; i1<len1; i1++){
if(typeof data6[i1] !== "string"){
const err18 = {instancePath:instancePath+"/completeness/missing/" + i1,schemaPath:"#/$defs/Completeness/properties/missing/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err18];
}
else {
vErrors.push(err18);
}
errors++;
}
}
}
else {
const err19 = {instancePath:instancePath+"/completeness/missing",schemaPath:"#/$defs/Completeness/properties/missing/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err19];
}
else {
vErrors.push(err19);
}
errors++;
}
}
if(data4.incomplete !== undefined){
let data8 = data4.incomplete;
if(Array.isArray(data8)){
const len2 = data8.length;
for(let i2=0; i2<len2; i2++){
if(typeof data8[i2] !== "string"){
const err20 = {instancePath:instancePath+"/completeness/incomplete/" + i2,schemaPath:"#/$defs/Completeness/properties/incomplete/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err20];
}
else {
vErrors.push(err20);
}
errors++;
}
}
}
else {
const err21 = {instancePath:instancePath+"/completeness/incomplete",schemaPath:"#/$defs/Completeness/properties/incomplete/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err21];
}
else {
vErrors.push(err21);
}
errors++;
}
}
if(data4.invalid !== undefined){
let data10 = data4.invalid;
if(Array.isArray(data10)){
const len3 = data10.length;
for(let i3=0; i3<len3; i3++){
if(typeof data10[i3] !== "string"){
const err22 = {instancePath:instancePath+"/completeness/invalid/" + i3,schemaPath:"#/$defs/Completeness/properties/invalid/items/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err22];
}
else {
vErrors.push(err22);
}
errors++;
}
}
}
else {
const err23 = {instancePath:instancePath+"/completeness/invalid",schemaPath:"#/$defs/Completeness/properties/invalid/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err23];
}
else {
vErrors.push(err23);
}
errors++;
}
}
}
else {
const err24 = {instancePath:instancePath+"/completeness",schemaPath:"#/$defs/Completeness/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err24];
}
else {
vErrors.push(err24);
}
errors++;
}
}
if(data.quality !== undefined){
if(!(validate41(data.quality, {instancePath:instancePath+"/quality",parentData:data,parentDataProperty:"quality",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate41.errors : vErrors.concat(validate41.errors);
errors = vErrors.length;
}
}
if(data.newer_failed_attempts !== undefined){
let data13 = data.newer_failed_attempts;
if(Array.isArray(data13)){
const len4 = data13.length;
for(let i4=0; i4<len4; i4++){
let data14 = data13[i4];
if(data14 && typeof data14 == "object" && !Array.isArray(data14)){
if(data14.indicator === undefined){
const err25 = {instancePath:instancePath+"/newer_failed_attempts/" + i4,schemaPath:"#/$defs/Attempt/required",keyword:"required",params:{missingProperty: "indicator"},message:"must have required property '"+"indicator"+"'"};
if(vErrors === null){
vErrors = [err25];
}
else {
vErrors.push(err25);
}
errors++;
}
if(data14.run_id === undefined){
const err26 = {instancePath:instancePath+"/newer_failed_attempts/" + i4,schemaPath:"#/$defs/Attempt/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err26];
}
else {
vErrors.push(err26);
}
errors++;
}
for(const key3 in data14){
if(!((key3 === "indicator") || (key3 === "run_id"))){
const err27 = {instancePath:instancePath+"/newer_failed_attempts/" + i4,schemaPath:"#/$defs/Attempt/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key3},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err27];
}
else {
vErrors.push(err27);
}
errors++;
}
}
if(data14.indicator !== undefined){
if(typeof data14.indicator !== "string"){
const err28 = {instancePath:instancePath+"/newer_failed_attempts/" + i4+"/indicator",schemaPath:"#/$defs/Attempt/properties/indicator/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err28];
}
else {
vErrors.push(err28);
}
errors++;
}
}
if(data14.run_id !== undefined){
if(typeof data14.run_id !== "string"){
const err29 = {instancePath:instancePath+"/newer_failed_attempts/" + i4+"/run_id",schemaPath:"#/$defs/Attempt/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err29];
}
else {
vErrors.push(err29);
}
errors++;
}
}
}
else {
const err30 = {instancePath:instancePath+"/newer_failed_attempts/" + i4,schemaPath:"#/$defs/Attempt/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err30];
}
else {
vErrors.push(err30);
}
errors++;
}
}
}
else {
const err31 = {instancePath:instancePath+"/newer_failed_attempts",schemaPath:"#/properties/newer_failed_attempts/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err31];
}
else {
vErrors.push(err31);
}
errors++;
}
}
}
else {
const err32 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err32];
}
else {
vErrors.push(err32);
}
errors++;
}
validate40.errors = vErrors;
return errors === 0;
}
validate40.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};


function validate20(data, {instancePath="", parentData, parentDataProperty, rootData=data, dynamicAnchors={}}={}){
/*# sourceURL="sdqe/indicators/1.0" */;
let vErrors = null;
let errors = 0;
const evaluated0 = validate20.evaluated;
if(evaluated0.dynamicProps){
evaluated0.props = undefined;
}
if(evaluated0.dynamicItems){
evaluated0.items = undefined;
}
if(data && typeof data == "object" && !Array.isArray(data)){
if(data.generator === undefined){
const err0 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "generator"},message:"must have required property '"+"generator"+"'"};
if(vErrors === null){
vErrors = [err0];
}
else {
vErrors.push(err0);
}
errors++;
}
if(data.project === undefined){
const err1 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "project"},message:"must have required property '"+"project"+"'"};
if(vErrors === null){
vErrors = [err1];
}
else {
vErrors.push(err1);
}
errors++;
}
if(data.as_of === undefined){
const err2 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "as_of"},message:"must have required property '"+"as_of"+"'"};
if(vErrors === null){
vErrors = [err2];
}
else {
vErrors.push(err2);
}
errors++;
}
if(data.reference === undefined){
const err3 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "reference"},message:"must have required property '"+"reference"+"'"};
if(vErrors === null){
vErrors = [err3];
}
else {
vErrors.push(err3);
}
errors++;
}
if(data.runs === undefined){
const err4 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "runs"},message:"must have required property '"+"runs"+"'"};
if(vErrors === null){
vErrors = [err4];
}
else {
vErrors.push(err4);
}
errors++;
}
if(data.artifacts === undefined){
const err5 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "artifacts"},message:"must have required property '"+"artifacts"+"'"};
if(vErrors === null){
vErrors = [err5];
}
else {
vErrors.push(err5);
}
errors++;
}
if(data.evidence === undefined){
const err6 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "evidence"},message:"must have required property '"+"evidence"+"'"};
if(vErrors === null){
vErrors = [err6];
}
else {
vErrors.push(err6);
}
errors++;
}
if(data.indicators === undefined){
const err7 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "indicators"},message:"must have required property '"+"indicators"+"'"};
if(vErrors === null){
vErrors = [err7];
}
else {
vErrors.push(err7);
}
errors++;
}
if(data.snapshot === undefined){
const err8 = {instancePath,schemaPath:"#/required",keyword:"required",params:{missingProperty: "snapshot"},message:"must have required property '"+"snapshot"+"'"};
if(vErrors === null){
vErrors = [err8];
}
else {
vErrors.push(err8);
}
errors++;
}
for(const key0 in data){
if(!(func1.call(schema31.properties, key0))){
const err9 = {instancePath,schemaPath:"#/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key0},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err9];
}
else {
vErrors.push(err9);
}
errors++;
}
}
if(data.schema_version !== undefined){
let data0 = data.schema_version;
if(typeof data0 !== "string"){
const err10 = {instancePath:instancePath+"/schema_version",schemaPath:"#/properties/schema_version/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err10];
}
else {
vErrors.push(err10);
}
errors++;
}
if("1.0" !== data0){
const err11 = {instancePath:instancePath+"/schema_version",schemaPath:"#/properties/schema_version/const",keyword:"const",params:{allowedValue: "1.0"},message:"must be equal to constant"};
if(vErrors === null){
vErrors = [err11];
}
else {
vErrors.push(err11);
}
errors++;
}
}
if(data.kind !== undefined){
let data1 = data.kind;
if(typeof data1 !== "string"){
const err12 = {instancePath:instancePath+"/kind",schemaPath:"#/properties/kind/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err12];
}
else {
vErrors.push(err12);
}
errors++;
}
if("indicators" !== data1){
const err13 = {instancePath:instancePath+"/kind",schemaPath:"#/properties/kind/const",keyword:"const",params:{allowedValue: "indicators"},message:"must be equal to constant"};
if(vErrors === null){
vErrors = [err13];
}
else {
vErrors.push(err13);
}
errors++;
}
}
if(data.indicators_version !== undefined){
let data2 = data.indicators_version;
if(typeof data2 !== "string"){
const err14 = {instancePath:instancePath+"/indicators_version",schemaPath:"#/properties/indicators_version/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err14];
}
else {
vErrors.push(err14);
}
errors++;
}
if("indicators.v1" !== data2){
const err15 = {instancePath:instancePath+"/indicators_version",schemaPath:"#/properties/indicators_version/const",keyword:"const",params:{allowedValue: "indicators.v1"},message:"must be equal to constant"};
if(vErrors === null){
vErrors = [err15];
}
else {
vErrors.push(err15);
}
errors++;
}
}
if(data.generator !== undefined){
let data3 = data.generator;
if(data3 && typeof data3 == "object" && !Array.isArray(data3)){
if(data3.version === undefined){
const err16 = {instancePath:instancePath+"/generator",schemaPath:"#/$defs/Generator/required",keyword:"required",params:{missingProperty: "version"},message:"must have required property '"+"version"+"'"};
if(vErrors === null){
vErrors = [err16];
}
else {
vErrors.push(err16);
}
errors++;
}
for(const key1 in data3){
if(!((key1 === "name") || (key1 === "version"))){
const err17 = {instancePath:instancePath+"/generator",schemaPath:"#/$defs/Generator/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key1},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err17];
}
else {
vErrors.push(err17);
}
errors++;
}
}
if(data3.name !== undefined){
let data4 = data3.name;
if(typeof data4 !== "string"){
const err18 = {instancePath:instancePath+"/generator/name",schemaPath:"#/$defs/Generator/properties/name/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err18];
}
else {
vErrors.push(err18);
}
errors++;
}
if("sdqe" !== data4){
const err19 = {instancePath:instancePath+"/generator/name",schemaPath:"#/$defs/Generator/properties/name/const",keyword:"const",params:{allowedValue: "sdqe"},message:"must be equal to constant"};
if(vErrors === null){
vErrors = [err19];
}
else {
vErrors.push(err19);
}
errors++;
}
}
if(data3.version !== undefined){
if(typeof data3.version !== "string"){
const err20 = {instancePath:instancePath+"/generator/version",schemaPath:"#/$defs/Generator/properties/version/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err20];
}
else {
vErrors.push(err20);
}
errors++;
}
}
}
else {
const err21 = {instancePath:instancePath+"/generator",schemaPath:"#/$defs/Generator/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err21];
}
else {
vErrors.push(err21);
}
errors++;
}
}
if(data.project !== undefined){
let data6 = data.project;
if(data6 && typeof data6 == "object" && !Array.isArray(data6)){
if(data6.data_origin === undefined){
const err22 = {instancePath:instancePath+"/project",schemaPath:"#/$defs/ProjectInfo/required",keyword:"required",params:{missingProperty: "data_origin"},message:"must have required property '"+"data_origin"+"'"};
if(vErrors === null){
vErrors = [err22];
}
else {
vErrors.push(err22);
}
errors++;
}
for(const key2 in data6){
if(!(key2 === "data_origin")){
const err23 = {instancePath:instancePath+"/project",schemaPath:"#/$defs/ProjectInfo/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key2},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err23];
}
else {
vErrors.push(err23);
}
errors++;
}
}
if(data6.data_origin !== undefined){
let data7 = data6.data_origin;
if(typeof data7 !== "string"){
const err24 = {instancePath:instancePath+"/project/data_origin",schemaPath:"#/$defs/ProjectInfo/properties/data_origin/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err24];
}
else {
vErrors.push(err24);
}
errors++;
}
if(!(((data7 === "real") || (data7 === "simulado")) || (data7 === "nao_declarada"))){
const err25 = {instancePath:instancePath+"/project/data_origin",schemaPath:"#/$defs/ProjectInfo/properties/data_origin/enum",keyword:"enum",params:{allowedValues: schema33.properties.data_origin.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err25];
}
else {
vErrors.push(err25);
}
errors++;
}
}
}
else {
const err26 = {instancePath:instancePath+"/project",schemaPath:"#/$defs/ProjectInfo/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err26];
}
else {
vErrors.push(err26);
}
errors++;
}
}
if(data.as_of !== undefined){
let data8 = data.as_of;
const _errs23 = errors;
let valid5 = false;
const _errs24 = errors;
if(typeof data8 !== "string"){
const err27 = {instancePath:instancePath+"/as_of",schemaPath:"#/properties/as_of/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err27];
}
else {
vErrors.push(err27);
}
errors++;
}
var _valid0 = _errs24 === errors;
valid5 = valid5 || _valid0;
const _errs26 = errors;
if(data8 !== null){
const err28 = {instancePath:instancePath+"/as_of",schemaPath:"#/properties/as_of/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err28];
}
else {
vErrors.push(err28);
}
errors++;
}
var _valid0 = _errs26 === errors;
valid5 = valid5 || _valid0;
if(!valid5){
const err29 = {instancePath:instancePath+"/as_of",schemaPath:"#/properties/as_of/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err29];
}
else {
vErrors.push(err29);
}
errors++;
}
else {
errors = _errs23;
if(vErrors !== null){
if(_errs23){
vErrors.length = _errs23;
}
else {
vErrors = null;
}
}
}
}
if(data.reference !== undefined){
let data9 = data.reference;
if(data9 && typeof data9 == "object" && !Array.isArray(data9)){
if(data9.source === undefined){
const err30 = {instancePath:instancePath+"/reference",schemaPath:"#/$defs/Reference/required",keyword:"required",params:{missingProperty: "source"},message:"must have required property '"+"source"+"'"};
if(vErrors === null){
vErrors = [err30];
}
else {
vErrors.push(err30);
}
errors++;
}
if(data9.inputs === undefined){
const err31 = {instancePath:instancePath+"/reference",schemaPath:"#/$defs/Reference/required",keyword:"required",params:{missingProperty: "inputs"},message:"must have required property '"+"inputs"+"'"};
if(vErrors === null){
vErrors = [err31];
}
else {
vErrors.push(err31);
}
errors++;
}
for(const key3 in data9){
if(!(((key3 === "source") || (key3 === "run_id")) || (key3 === "inputs"))){
const err32 = {instancePath:instancePath+"/reference",schemaPath:"#/$defs/Reference/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key3},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err32];
}
else {
vErrors.push(err32);
}
errors++;
}
}
if(data9.source !== undefined){
let data10 = data9.source;
if(typeof data10 !== "string"){
const err33 = {instancePath:instancePath+"/reference/source",schemaPath:"#/$defs/Reference/properties/source/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err33];
}
else {
vErrors.push(err33);
}
errors++;
}
if(!((data10 === "projeto") || (data10 === "execucao_base"))){
const err34 = {instancePath:instancePath+"/reference/source",schemaPath:"#/$defs/Reference/properties/source/enum",keyword:"enum",params:{allowedValues: schema34.properties.source.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err34];
}
else {
vErrors.push(err34);
}
errors++;
}
}
if(data9.run_id !== undefined){
let data11 = data9.run_id;
const _errs35 = errors;
let valid8 = false;
const _errs36 = errors;
if(typeof data11 !== "string"){
const err35 = {instancePath:instancePath+"/reference/run_id",schemaPath:"#/$defs/Reference/properties/run_id/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err35];
}
else {
vErrors.push(err35);
}
errors++;
}
var _valid1 = _errs36 === errors;
valid8 = valid8 || _valid1;
const _errs38 = errors;
if(data11 !== null){
const err36 = {instancePath:instancePath+"/reference/run_id",schemaPath:"#/$defs/Reference/properties/run_id/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err36];
}
else {
vErrors.push(err36);
}
errors++;
}
var _valid1 = _errs38 === errors;
valid8 = valid8 || _valid1;
if(!valid8){
const err37 = {instancePath:instancePath+"/reference/run_id",schemaPath:"#/$defs/Reference/properties/run_id/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err37];
}
else {
vErrors.push(err37);
}
errors++;
}
else {
errors = _errs35;
if(vErrors !== null){
if(_errs35){
vErrors.length = _errs35;
}
else {
vErrors = null;
}
}
}
}
if(data9.inputs !== undefined){
let data12 = data9.inputs;
if(data12 && typeof data12 == "object" && !Array.isArray(data12)){
for(const key4 in data12){
let data13 = data12[key4];
const _errs44 = errors;
let valid10 = false;
const _errs45 = errors;
if(typeof data13 !== "string"){
const err38 = {instancePath:instancePath+"/reference/inputs/" + key4.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/$defs/Reference/properties/inputs/additionalProperties/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err38];
}
else {
vErrors.push(err38);
}
errors++;
}
var _valid2 = _errs45 === errors;
valid10 = valid10 || _valid2;
const _errs47 = errors;
if(data13 !== null){
const err39 = {instancePath:instancePath+"/reference/inputs/" + key4.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/$defs/Reference/properties/inputs/additionalProperties/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err39];
}
else {
vErrors.push(err39);
}
errors++;
}
var _valid2 = _errs47 === errors;
valid10 = valid10 || _valid2;
if(!valid10){
const err40 = {instancePath:instancePath+"/reference/inputs/" + key4.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/$defs/Reference/properties/inputs/additionalProperties/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err40];
}
else {
vErrors.push(err40);
}
errors++;
}
else {
errors = _errs44;
if(vErrors !== null){
if(_errs44){
vErrors.length = _errs44;
}
else {
vErrors = null;
}
}
}
}
}
else {
const err41 = {instancePath:instancePath+"/reference/inputs",schemaPath:"#/$defs/Reference/properties/inputs/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err41];
}
else {
vErrors.push(err41);
}
errors++;
}
}
}
else {
const err42 = {instancePath:instancePath+"/reference",schemaPath:"#/$defs/Reference/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err42];
}
else {
vErrors.push(err42);
}
errors++;
}
}
if(data.runs !== undefined){
let data14 = data.runs;
if(Array.isArray(data14)){
const len0 = data14.length;
for(let i0=0; i0<len0; i0++){
let data15 = data14[i0];
if(data15 && typeof data15 == "object" && !Array.isArray(data15)){
if(data15.run_id === undefined){
const err43 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err43];
}
else {
vErrors.push(err43);
}
errors++;
}
if(data15.command === undefined){
const err44 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/required",keyword:"required",params:{missingProperty: "command"},message:"must have required property '"+"command"+"'"};
if(vErrors === null){
vErrors = [err44];
}
else {
vErrors.push(err44);
}
errors++;
}
if(data15.finished_at === undefined){
const err45 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/required",keyword:"required",params:{missingProperty: "finished_at"},message:"must have required property '"+"finished_at"+"'"};
if(vErrors === null){
vErrors = [err45];
}
else {
vErrors.push(err45);
}
errors++;
}
if(data15.status === undefined){
const err46 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/required",keyword:"required",params:{missingProperty: "status"},message:"must have required property '"+"status"+"'"};
if(vErrors === null){
vErrors = [err46];
}
else {
vErrors.push(err46);
}
errors++;
}
if(data15.format === undefined){
const err47 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/required",keyword:"required",params:{missingProperty: "format"},message:"must have required property '"+"format"+"'"};
if(vErrors === null){
vErrors = [err47];
}
else {
vErrors.push(err47);
}
errors++;
}
if(data15.data_origin === undefined){
const err48 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/required",keyword:"required",params:{missingProperty: "data_origin"},message:"must have required property '"+"data_origin"+"'"};
if(vErrors === null){
vErrors = [err48];
}
else {
vErrors.push(err48);
}
errors++;
}
if(data15.inputs === undefined){
const err49 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/required",keyword:"required",params:{missingProperty: "inputs"},message:"must have required property '"+"inputs"+"'"};
if(vErrors === null){
vErrors = [err49];
}
else {
vErrors.push(err49);
}
errors++;
}
for(const key5 in data15){
if(!(((((((key5 === "run_id") || (key5 === "command")) || (key5 === "finished_at")) || (key5 === "status")) || (key5 === "format")) || (key5 === "data_origin")) || (key5 === "inputs"))){
const err50 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key5},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err50];
}
else {
vErrors.push(err50);
}
errors++;
}
}
if(data15.run_id !== undefined){
if(typeof data15.run_id !== "string"){
const err51 = {instancePath:instancePath+"/runs/" + i0+"/run_id",schemaPath:"#/$defs/RunRef/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err51];
}
else {
vErrors.push(err51);
}
errors++;
}
}
if(data15.command !== undefined){
if(typeof data15.command !== "string"){
const err52 = {instancePath:instancePath+"/runs/" + i0+"/command",schemaPath:"#/$defs/RunRef/properties/command/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err52];
}
else {
vErrors.push(err52);
}
errors++;
}
}
if(data15.finished_at !== undefined){
let data18 = data15.finished_at;
const _errs60 = errors;
let valid15 = false;
const _errs61 = errors;
if(typeof data18 !== "string"){
const err53 = {instancePath:instancePath+"/runs/" + i0+"/finished_at",schemaPath:"#/$defs/RunRef/properties/finished_at/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err53];
}
else {
vErrors.push(err53);
}
errors++;
}
var _valid3 = _errs61 === errors;
valid15 = valid15 || _valid3;
const _errs63 = errors;
if(data18 !== null){
const err54 = {instancePath:instancePath+"/runs/" + i0+"/finished_at",schemaPath:"#/$defs/RunRef/properties/finished_at/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err54];
}
else {
vErrors.push(err54);
}
errors++;
}
var _valid3 = _errs63 === errors;
valid15 = valid15 || _valid3;
if(!valid15){
const err55 = {instancePath:instancePath+"/runs/" + i0+"/finished_at",schemaPath:"#/$defs/RunRef/properties/finished_at/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err55];
}
else {
vErrors.push(err55);
}
errors++;
}
else {
errors = _errs60;
if(vErrors !== null){
if(_errs60){
vErrors.length = _errs60;
}
else {
vErrors = null;
}
}
}
}
if(data15.status !== undefined){
let data19 = data15.status;
if(typeof data19 !== "string"){
const err56 = {instancePath:instancePath+"/runs/" + i0+"/status",schemaPath:"#/$defs/RunRef/properties/status/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err56];
}
else {
vErrors.push(err56);
}
errors++;
}
if(!((data19 === "completa") || (data19 === "incompleta"))){
const err57 = {instancePath:instancePath+"/runs/" + i0+"/status",schemaPath:"#/$defs/RunRef/properties/status/enum",keyword:"enum",params:{allowedValues: schema35.properties.status.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err57];
}
else {
vErrors.push(err57);
}
errors++;
}
}
if(data15.format !== undefined){
if(typeof data15.format !== "string"){
const err58 = {instancePath:instancePath+"/runs/" + i0+"/format",schemaPath:"#/$defs/RunRef/properties/format/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err58];
}
else {
vErrors.push(err58);
}
errors++;
}
}
if(data15.data_origin !== undefined){
let data21 = data15.data_origin;
if(typeof data21 !== "string"){
const err59 = {instancePath:instancePath+"/runs/" + i0+"/data_origin",schemaPath:"#/$defs/RunRef/properties/data_origin/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err59];
}
else {
vErrors.push(err59);
}
errors++;
}
if(!(((data21 === "real") || (data21 === "simulado")) || (data21 === "nao_declarada"))){
const err60 = {instancePath:instancePath+"/runs/" + i0+"/data_origin",schemaPath:"#/$defs/RunRef/properties/data_origin/enum",keyword:"enum",params:{allowedValues: schema35.properties.data_origin.enum},message:"must be equal to one of the allowed values"};
if(vErrors === null){
vErrors = [err60];
}
else {
vErrors.push(err60);
}
errors++;
}
}
if(data15.inputs !== undefined){
let data22 = data15.inputs;
if(data22 && typeof data22 == "object" && !Array.isArray(data22)){
for(const key6 in data22){
let data23 = data22[key6];
const _errs75 = errors;
let valid17 = false;
const _errs76 = errors;
if(typeof data23 !== "string"){
const err61 = {instancePath:instancePath+"/runs/" + i0+"/inputs/" + key6.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/$defs/RunRef/properties/inputs/additionalProperties/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err61];
}
else {
vErrors.push(err61);
}
errors++;
}
var _valid4 = _errs76 === errors;
valid17 = valid17 || _valid4;
const _errs78 = errors;
if(data23 !== null){
const err62 = {instancePath:instancePath+"/runs/" + i0+"/inputs/" + key6.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/$defs/RunRef/properties/inputs/additionalProperties/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err62];
}
else {
vErrors.push(err62);
}
errors++;
}
var _valid4 = _errs78 === errors;
valid17 = valid17 || _valid4;
if(!valid17){
const err63 = {instancePath:instancePath+"/runs/" + i0+"/inputs/" + key6.replace(/~/g, "~0").replace(/\//g, "~1"),schemaPath:"#/$defs/RunRef/properties/inputs/additionalProperties/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err63];
}
else {
vErrors.push(err63);
}
errors++;
}
else {
errors = _errs75;
if(vErrors !== null){
if(_errs75){
vErrors.length = _errs75;
}
else {
vErrors = null;
}
}
}
}
}
else {
const err64 = {instancePath:instancePath+"/runs/" + i0+"/inputs",schemaPath:"#/$defs/RunRef/properties/inputs/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err64];
}
else {
vErrors.push(err64);
}
errors++;
}
}
}
else {
const err65 = {instancePath:instancePath+"/runs/" + i0,schemaPath:"#/$defs/RunRef/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err65];
}
else {
vErrors.push(err65);
}
errors++;
}
}
}
else {
const err66 = {instancePath:instancePath+"/runs",schemaPath:"#/properties/runs/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err66];
}
else {
vErrors.push(err66);
}
errors++;
}
}
if(data.artifacts !== undefined){
let data24 = data.artifacts;
if(Array.isArray(data24)){
const len1 = data24.length;
for(let i1=0; i1<len1; i1++){
let data25 = data24[i1];
if(data25 && typeof data25 == "object" && !Array.isArray(data25)){
if(data25.id === undefined){
const err67 = {instancePath:instancePath+"/artifacts/" + i1,schemaPath:"#/$defs/ArtifactRef/required",keyword:"required",params:{missingProperty: "id"},message:"must have required property '"+"id"+"'"};
if(vErrors === null){
vErrors = [err67];
}
else {
vErrors.push(err67);
}
errors++;
}
if(data25.run_id === undefined){
const err68 = {instancePath:instancePath+"/artifacts/" + i1,schemaPath:"#/$defs/ArtifactRef/required",keyword:"required",params:{missingProperty: "run_id"},message:"must have required property '"+"run_id"+"'"};
if(vErrors === null){
vErrors = [err68];
}
else {
vErrors.push(err68);
}
errors++;
}
if(data25.kind === undefined){
const err69 = {instancePath:instancePath+"/artifacts/" + i1,schemaPath:"#/$defs/ArtifactRef/required",keyword:"required",params:{missingProperty: "kind"},message:"must have required property '"+"kind"+"'"};
if(vErrors === null){
vErrors = [err69];
}
else {
vErrors.push(err69);
}
errors++;
}
if(data25.path === undefined){
const err70 = {instancePath:instancePath+"/artifacts/" + i1,schemaPath:"#/$defs/ArtifactRef/required",keyword:"required",params:{missingProperty: "path"},message:"must have required property '"+"path"+"'"};
if(vErrors === null){
vErrors = [err70];
}
else {
vErrors.push(err70);
}
errors++;
}
if(data25.sha256 === undefined){
const err71 = {instancePath:instancePath+"/artifacts/" + i1,schemaPath:"#/$defs/ArtifactRef/required",keyword:"required",params:{missingProperty: "sha256"},message:"must have required property '"+"sha256"+"'"};
if(vErrors === null){
vErrors = [err71];
}
else {
vErrors.push(err71);
}
errors++;
}
for(const key7 in data25){
if(!(((((key7 === "id") || (key7 === "run_id")) || (key7 === "kind")) || (key7 === "path")) || (key7 === "sha256"))){
const err72 = {instancePath:instancePath+"/artifacts/" + i1,schemaPath:"#/$defs/ArtifactRef/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key7},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err72];
}
else {
vErrors.push(err72);
}
errors++;
}
}
if(data25.id !== undefined){
if(typeof data25.id !== "string"){
const err73 = {instancePath:instancePath+"/artifacts/" + i1+"/id",schemaPath:"#/$defs/ArtifactRef/properties/id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err73];
}
else {
vErrors.push(err73);
}
errors++;
}
}
if(data25.run_id !== undefined){
if(typeof data25.run_id !== "string"){
const err74 = {instancePath:instancePath+"/artifacts/" + i1+"/run_id",schemaPath:"#/$defs/ArtifactRef/properties/run_id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err74];
}
else {
vErrors.push(err74);
}
errors++;
}
}
if(data25.kind !== undefined){
if(typeof data25.kind !== "string"){
const err75 = {instancePath:instancePath+"/artifacts/" + i1+"/kind",schemaPath:"#/$defs/ArtifactRef/properties/kind/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err75];
}
else {
vErrors.push(err75);
}
errors++;
}
}
if(data25.path !== undefined){
if(typeof data25.path !== "string"){
const err76 = {instancePath:instancePath+"/artifacts/" + i1+"/path",schemaPath:"#/$defs/ArtifactRef/properties/path/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err76];
}
else {
vErrors.push(err76);
}
errors++;
}
}
if(data25.sha256 !== undefined){
if(typeof data25.sha256 !== "string"){
const err77 = {instancePath:instancePath+"/artifacts/" + i1+"/sha256",schemaPath:"#/$defs/ArtifactRef/properties/sha256/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err77];
}
else {
vErrors.push(err77);
}
errors++;
}
}
}
else {
const err78 = {instancePath:instancePath+"/artifacts/" + i1,schemaPath:"#/$defs/ArtifactRef/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err78];
}
else {
vErrors.push(err78);
}
errors++;
}
}
}
else {
const err79 = {instancePath:instancePath+"/artifacts",schemaPath:"#/properties/artifacts/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err79];
}
else {
vErrors.push(err79);
}
errors++;
}
}
if(data.evidence !== undefined){
let data31 = data.evidence;
if(Array.isArray(data31)){
const len2 = data31.length;
for(let i2=0; i2<len2; i2++){
let data32 = data31[i2];
if(data32 && typeof data32 == "object" && !Array.isArray(data32)){
if(data32.id === undefined){
const err80 = {instancePath:instancePath+"/evidence/" + i2,schemaPath:"#/$defs/Evidence/required",keyword:"required",params:{missingProperty: "id"},message:"must have required property '"+"id"+"'"};
if(vErrors === null){
vErrors = [err80];
}
else {
vErrors.push(err80);
}
errors++;
}
if(data32.artifact === undefined){
const err81 = {instancePath:instancePath+"/evidence/" + i2,schemaPath:"#/$defs/Evidence/required",keyword:"required",params:{missingProperty: "artifact"},message:"must have required property '"+"artifact"+"'"};
if(vErrors === null){
vErrors = [err81];
}
else {
vErrors.push(err81);
}
errors++;
}
if(data32.pointer === undefined){
const err82 = {instancePath:instancePath+"/evidence/" + i2,schemaPath:"#/$defs/Evidence/required",keyword:"required",params:{missingProperty: "pointer"},message:"must have required property '"+"pointer"+"'"};
if(vErrors === null){
vErrors = [err82];
}
else {
vErrors.push(err82);
}
errors++;
}
for(const key8 in data32){
if(!(((((key8 === "id") || (key8 === "artifact")) || (key8 === "pointer")) || (key8 === "line")) || (key8 === "excerpt"))){
const err83 = {instancePath:instancePath+"/evidence/" + i2,schemaPath:"#/$defs/Evidence/additionalProperties",keyword:"additionalProperties",params:{additionalProperty: key8},message:"must NOT have additional properties"};
if(vErrors === null){
vErrors = [err83];
}
else {
vErrors.push(err83);
}
errors++;
}
}
if(data32.id !== undefined){
if(typeof data32.id !== "string"){
const err84 = {instancePath:instancePath+"/evidence/" + i2+"/id",schemaPath:"#/$defs/Evidence/properties/id/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err84];
}
else {
vErrors.push(err84);
}
errors++;
}
}
if(data32.artifact !== undefined){
if(typeof data32.artifact !== "string"){
const err85 = {instancePath:instancePath+"/evidence/" + i2+"/artifact",schemaPath:"#/$defs/Evidence/properties/artifact/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err85];
}
else {
vErrors.push(err85);
}
errors++;
}
}
if(data32.pointer !== undefined){
if(typeof data32.pointer !== "string"){
const err86 = {instancePath:instancePath+"/evidence/" + i2+"/pointer",schemaPath:"#/$defs/Evidence/properties/pointer/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err86];
}
else {
vErrors.push(err86);
}
errors++;
}
}
if(data32.line !== undefined){
let data36 = data32.line;
const _errs109 = errors;
let valid26 = false;
const _errs110 = errors;
if(!((typeof data36 == "number") && (!(data36 % 1) && !isNaN(data36)))){
const err87 = {instancePath:instancePath+"/evidence/" + i2+"/line",schemaPath:"#/$defs/Evidence/properties/line/anyOf/0/type",keyword:"type",params:{type: "integer"},message:"must be integer"};
if(vErrors === null){
vErrors = [err87];
}
else {
vErrors.push(err87);
}
errors++;
}
var _valid5 = _errs110 === errors;
valid26 = valid26 || _valid5;
const _errs112 = errors;
if(data36 !== null){
const err88 = {instancePath:instancePath+"/evidence/" + i2+"/line",schemaPath:"#/$defs/Evidence/properties/line/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err88];
}
else {
vErrors.push(err88);
}
errors++;
}
var _valid5 = _errs112 === errors;
valid26 = valid26 || _valid5;
if(!valid26){
const err89 = {instancePath:instancePath+"/evidence/" + i2+"/line",schemaPath:"#/$defs/Evidence/properties/line/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err89];
}
else {
vErrors.push(err89);
}
errors++;
}
else {
errors = _errs109;
if(vErrors !== null){
if(_errs109){
vErrors.length = _errs109;
}
else {
vErrors = null;
}
}
}
}
if(data32.excerpt !== undefined){
let data37 = data32.excerpt;
const _errs115 = errors;
let valid27 = false;
const _errs116 = errors;
if(typeof data37 !== "string"){
const err90 = {instancePath:instancePath+"/evidence/" + i2+"/excerpt",schemaPath:"#/$defs/Evidence/properties/excerpt/anyOf/0/type",keyword:"type",params:{type: "string"},message:"must be string"};
if(vErrors === null){
vErrors = [err90];
}
else {
vErrors.push(err90);
}
errors++;
}
var _valid6 = _errs116 === errors;
valid27 = valid27 || _valid6;
const _errs118 = errors;
if(data37 !== null){
const err91 = {instancePath:instancePath+"/evidence/" + i2+"/excerpt",schemaPath:"#/$defs/Evidence/properties/excerpt/anyOf/1/type",keyword:"type",params:{type: "null"},message:"must be null"};
if(vErrors === null){
vErrors = [err91];
}
else {
vErrors.push(err91);
}
errors++;
}
var _valid6 = _errs118 === errors;
valid27 = valid27 || _valid6;
if(!valid27){
const err92 = {instancePath:instancePath+"/evidence/" + i2+"/excerpt",schemaPath:"#/$defs/Evidence/properties/excerpt/anyOf",keyword:"anyOf",params:{},message:"must match a schema in anyOf"};
if(vErrors === null){
vErrors = [err92];
}
else {
vErrors.push(err92);
}
errors++;
}
else {
errors = _errs115;
if(vErrors !== null){
if(_errs115){
vErrors.length = _errs115;
}
else {
vErrors = null;
}
}
}
}
}
else {
const err93 = {instancePath:instancePath+"/evidence/" + i2,schemaPath:"#/$defs/Evidence/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err93];
}
else {
vErrors.push(err93);
}
errors++;
}
}
}
else {
const err94 = {instancePath:instancePath+"/evidence",schemaPath:"#/properties/evidence/type",keyword:"type",params:{type: "array"},message:"must be array"};
if(vErrors === null){
vErrors = [err94];
}
else {
vErrors.push(err94);
}
errors++;
}
}
if(data.indicators !== undefined){
if(!(validate21(data.indicators, {instancePath:instancePath+"/indicators",parentData:data,parentDataProperty:"indicators",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate21.errors : vErrors.concat(validate21.errors);
errors = vErrors.length;
}
}
if(data.snapshot !== undefined){
if(!(validate40(data.snapshot, {instancePath:instancePath+"/snapshot",parentData:data,parentDataProperty:"snapshot",rootData,dynamicAnchors}))){
vErrors = vErrors === null ? validate40.errors : vErrors.concat(validate40.errors);
errors = vErrors.length;
}
}
}
else {
const err95 = {instancePath,schemaPath:"#/type",keyword:"type",params:{type: "object"},message:"must be object"};
if(vErrors === null){
vErrors = [err95];
}
else {
vErrors.push(err95);
}
errors++;
}
validate20.errors = vErrors;
return errors === 0;
}
validate20.evaluated = {"props":true,"dynamicProps":false,"dynamicItems":false};

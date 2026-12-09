// Power Query M Reference Template — Load Star Schema CSVs into Power BI Desktop
// Replace `BaseFolder` with your local path to `IPL_Dashboard/data/processed`

let
    BaseFolder = "C:\Users\prashant yadav\OneDrive\Desktop\CODE\IPL-Performance-Dashboard\IPL_Dashboard\data\processed\",

    LoadCsv = (FileName as text) as table =>
        let
            Source = Csv.Document(
                File.Contents(BaseFolder & FileName),
                [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
            ),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])
        in
            Promoted,

    dim_season = Table.TransformColumnTypes(LoadCsv("dim_season.csv"), {
        {"season_id", Int64.Type}, {"season_year", Int64.Type}, {"total_matches", Int64.Type}
    }),
    dim_team = Table.TransformColumnTypes(LoadCsv("dim_team.csv"), {
        {"team_id", Int64.Type}, {"is_active", Int64.Type}
    }),
    dim_venue = Table.TransformColumnTypes(LoadCsv("dim_venue.csv"), {
        {"venue_id", Int64.Type}, {"raw_variants_count", Int64.Type}
    }),
    dim_player = Table.TransformColumnTypes(LoadCsv("dim_player.csv"), {
        {"player_id", Int64.Type}, {"first_season", Int64.Type}, {"last_season", Int64.Type}
    }),
    dim_match = Table.TransformColumnTypes(LoadCsv("dim_match.csv"), {
        {"match_id", Int64.Type}, {"season_id", Int64.Type}, {"season_year", Int64.Type},
        {"match_date", type date}, {"venue_id", Int64.Type}, {"team1_id", Int64.Type},
        {"team2_id", Int64.Type}, {"winner_team_id", Int64.Type}, {"is_super_over_tie", Int64.Type}
    })
in
    dim_match

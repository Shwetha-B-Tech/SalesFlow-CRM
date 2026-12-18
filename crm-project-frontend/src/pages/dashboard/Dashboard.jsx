
import { Box, Typography, Paper } from "@mui/material";

function Dashboard() {
  return (
    <Box sx={{ p: 4 }}>
      <Typography variant="h4" fontWeight="bold">
        Dashboard
      </Typography>

      <Typography color="text.secondary" sx={{ mt: 1 }}>
        Welcome to SalesFlow CRM!
      </Typography>

      <Paper sx={{ mt: 4, p: 3 }}>
        <Typography variant="h6">
          Welcome to your Sales Dashboard
        </Typography>
      </Paper>
    </Box>
  );
}

export default Dashboard;
